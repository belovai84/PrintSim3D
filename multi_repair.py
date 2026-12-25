"""Conservative, bounded sequential pose search; never edits original meshes."""
from dataclasses import dataclass
import numpy as np
from i18n import t
from simulation import RotationRun,VOLUME_EPS
from repair import search_pose,verified_pose,PoseProposal

def hits_of(meshes):
    return RotationRun(meshes,{}).frame(0)[1]

def volumes(hits):
    return {(i,j):v for i,j,v,_ in hits}

def total(hits):
    return sum(v for _,_,v,_ in hits)

@dataclass
class MultiProposal:
    fixed: tuple
    steps: list
    before: list
    after: list

def verify_multi(meshes,proposal):
    """Repeat each verified step and enforce original pairwise volume bound."""
    n=len(meshes)
    if not 2<=n<=8 or not proposal.fixed or any(i<0 or i>=n for i in proposal.fixed):
        raise ValueError(t('Invalid pose search settings.'))
    before=hits_of(meshes)
    ms=[m.copy() for m in meshes];seen=set()
    for p in proposal.steps:
        if p.part in proposal.fixed or p.part in seen or not 0<=p.part<n:
            raise ValueError(t('Pose verification failed.'))
        ms,_=verified_pose(ms,p);seen.add(p.part)
    after=hits_of(ms);old=volumes(before)
    if any(v>old.get((i,j),0)+VOLUME_EPS for i,j,v,_ in after):
        raise ValueError(t('Pose verification failed.'))
    if proposal.steps and total(before)-total(after)<=VOLUME_EPS:
        raise ValueError(t('Pose verification failed.'))
    return ms,after

def search_multi(meshes,fixed):
    """Keep >=1 reference part fixed, move each other part at most once.
    Greedy search, no simultaneous search, insertion-path or joint constraints.
    At most (n-1)*n/2 single-part scans."""
    fixed=tuple(sorted(set(fixed)));n=len(meshes)
    if not 2<=n<=8 or not fixed or any(i<0 or i>=n for i in fixed):
        raise ValueError(t('Invalid pose search settings.'))
    ms=[m.copy() for m in meshes]
    before=hits_of(ms);after=before;steps=[];available=set(range(n))-set(fixed)
    while after and available:
        involved={i for a,b,_,_ in after for i in (a,b)}
        options=[]
        for i in sorted(available & involved):
            options.extend(search_pose(ms,i,limit=1))
        if not options:break
        p=min(options,key=lambda c:(c.pairs,round(c.total,6),abs(c.amount)/(2 if c.kind=='shift' else 15),c.part))
        ms,after=verified_pose(ms,p)
        steps.append(p);available.remove(p.part)
    plan=MultiProposal(fixed,steps,before,after)
    if steps:
        _,plan.after=verify_multi(meshes,plan)
    return plan

def comparison(before,after):
    return t('Före: {0} par, {1:.6f} mm³ | Efter: {2} par, {3:.6f} mm³',len(before),total(before),len(after),total(after))

def diagnosis(hits,names,meshes=None):
    """Evidence from intersection bounds, not suggested cut dimensions."""
    if not hits:return t('Inget volymöverlapp i detta slutläge. Kontrollera passform, insättningsväg och rörelse separat.')
    out=[t('Kvarvarande kollisioner – kontrollera konstruktionen i CAD:')]
    detected={}
    if meshes is not None:
        from features import detect
        for i in sorted({i for a,b,_,_ in hits for i in (a,b)}):
            try:detected[i]=detect(meshes[i])
            except Exception:detected[i]=[]
    for i,j,v,g in hits:
        e=g.extents if g is not None else (0,0,0)
        out.append(t('{0} / {1}: {2:.6f} mm³. Överlappets XYZ-utbredning: {3:.3f} × {4:.3f} × {5:.3f} mm.',names[i],names[j],v,*e))
        # Only report compatible coaxial cylinder candidates crossing the overlap's axial interval.
        # This is not a claim that the surfaces caused the collision.
        if g is not None and detected:
            candidates=[]
            for a,b in [(i,j),(j,i)]:
                for sh in detected.get(a,[]):
                    for ho in detected.get(b,[]):
                        if sh.kind!='shaft' or ho.kind!='hole' or abs(sh.axis@ho.axis)<.999:continue
                        d=ho.center-sh.center;offset=float(np.linalg.norm(d-sh.axis*(d@sh.axis)))
                        if offset>.1 or not .6<=ho.radius/sh.radius<=1.5:continue
                        zs=g.vertices@sh.axis;mid=float(sh.center@sh.axis);mid2=float(ho.center@sh.axis)
                        low=max(float(zs.min()),mid-sh.length/2,mid2-ho.length/2)
                        high=min(float(zs.max()),mid+sh.length/2,mid2+ho.length/2)
                        if high-low<=.02:continue
                        clearance=2*(ho.minimum_radius-sh.maximum_radius-offset)
                        if clearance>=.2:continue
                        candidates.append((abs(ho.radius-sh.radius),a,b,sh.diameter,ho.diameter,clearance))
            if candidates:
                _,a,b,ds,dh,cl=min(candidates)
                out.append(t('Möjligt axel/hål-par: {0} Ø{1:.3f} mm → {2} Ø{3:.3f} mm; uppskattat diametralt spel {4:.3f} mm. Kontrollera måtten i CAD; välj provat spel för utskriften.',names[a],ds,names[b],dh,cl))
    out.append(t('Om delarna måste behålla sitt läge: kontrollera hål, axeldiameter, anslag och tandluckor. Mät aktuell passning och överväg mer spel eller lokal omformning i CAD. XYZ-utbredningen är inte ett avverkningsmått. Ingen STL ändras.'))
    return '\n'.join(out)
