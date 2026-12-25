"""Bounded pose search, not geometric redesign or path planning."""
from dataclasses import dataclass
import numpy as np
from i18n import t
from core import rotation
from simulation import RotationRun,VOLUME_EPS
from solid import solid,intersection_solids

@dataclass
class PoseProposal:
    part: int
    transform: np.ndarray
    axis: str
    amount: float
    kind: str
    total: float
    pairs: int

def search_pose(meshes,part,max_mm=2.,max_deg=15.,limit=5):
    if not 2<=len(meshes)<=8 or not 0<=part<len(meshes) or not 0<max_mm<=5 or not 0<max_deg<=45:
        raise ValueError(t('Invalid pose search settings.'))
    run=RotationRun(meshes,{})
    base=run.frame(0)[1]
    old={(i,j):v for i,j,v,_ in base}
    original=sum(old.values())
    if not any(part in p for p in old):return []
    keep={p:v for p,v in old.items() if part not in p}
    pivot=meshes[part].bounds.mean(axis=0)
    candidates=[]
    for kind,values,cap in [('shift',(.05,.1,.25,.5,1,2,3,5),max_mm),('rotate',(1,2,5,10,15,30,45),max_deg)]:
        for i,axis in enumerate('XYZ'):
            for value in sorted(set([v for v in values if v<=cap]+[cap])):
                for sign in (-1,1):
                    v=value*sign;unit=np.eye(3)[i]
                    mat=np.eye(4)
                    if kind=='shift':mat[:3,3]=unit*v
                    else:mat=rotation(unit,pivot,v)
                    moving=solid(meshes[part].copy().apply_transform(mat))
                    new=dict(keep)
                    for j,other in enumerate(run.solids):
                        if j==part:continue
                        key=tuple(sorted([part,j]));vol,_=intersection_solids(moving,other)
                        if vol>VOLUME_EPS:new[key]=vol
                    # Never create a new collision pair or worsen an existing one.
                    if any(v>old.get(p,0)+VOLUME_EPS for p,v in new.items()):continue
                    total=sum(new.values())
                    if original-total>VOLUME_EPS:candidates.append(PoseProposal(part,mat,axis,v,kind,total,len(new)))
    candidates.sort(key=lambda c:(c.pairs,c.total,abs(c.amount)/(max_mm if c.kind=='shift' else max_deg)))
    return candidates[:limit]

def verified_pose(meshes,proposal):
    before={(i,j):v for i,j,v,_ in RotationRun(meshes,{}).frame(0)[1]}
    result=[m.copy() for m in meshes];result[proposal.part].apply_transform(proposal.transform)
    hits=RotationRun(result,{}).frame(0)[1]
    if any(v>before.get((i,j),0)+VOLUME_EPS for i,j,v,_ in hits) or sum(v for _,_,v,_ in hits)>=sum(before.values())-VOLUME_EPS:
        raise ValueError(t('Pose verification failed.'))
    return result,hits
