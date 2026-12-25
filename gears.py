"""Experimental recognition of rotationally periodic outer profiles.
It counts repeat lobes; it cannot certify an involute, pitch module, or mesh contact.
"""
from dataclasses import dataclass
import numpy as np
import trimesh
from features import detect,frame

@dataclass(frozen=True)
class GearProfile:
    teeth:int
    center:np.ndarray
    axis:np.ndarray
    root_radius:float
    outer_radius:float
    depth:float
    @property
    def module_estimate(self):return 2*self.outer_radius/(self.teeth+2)


def radial_profile(mesh,center,axis,z,n=2048):
    u,v,a=frame(axis);origin=center+a*z
    segments=trimesh.intersections.mesh_plane(mesh,a,origin)
    if not len(segments) or len(segments)>10000:return None
    pts=(segments-origin)@np.column_stack((u,v));p=pts[:,0,:];d=pts[:,1,:]-p
    angles=np.arange(n)*2*np.pi/n;ray=np.column_stack((np.cos(angles),np.sin(angles)));out=[]
    num=p[:,0]*d[:,1]-p[:,1]*d[:,0]
    for r in np.array_split(ray,32):
        den=r[:,0,None]*d[None,:,1]-r[:,1,None]*d[None,:,0]
        unum=p[None,:,0]*r[:,1,None]-p[None,:,1]*r[:,0,None]
        with np.errstate(divide='ignore',invalid='ignore'):
            t=num[None,:]/den;w=unum/den
        valid=(abs(den)>1e-10)&(t>=0)&(w>=-1e-8)&(w<=1+1e-8)
        out.extend(np.max(np.where(valid,t,-np.inf),axis=1))
    return np.asarray(out) if np.isfinite(out).all() else None


def periodic(r):
    if r is None:return None
    lo,hi=np.percentile(r,[5,95]);depth=hi-lo
    # Reject smooth faceted circles whose radial ripple is only tessellation.
    if depth<max(.12,.022*hi):return None
    f=np.fft.rfft(r-r.mean());power=abs(f)**2; band=power[6:101];k=int(np.argmax(band)+6)
    if not power.sum()>0 or power[k]/power.sum()<.5:return None
    harmonics=np.arange(k,len(power),k);coherence=float(power[harmonics].sum()/power.sum())
    if coherence<.80:return None
    return k, float(np.angle(f[k])),float(lo),float(hi),float(depth)


def identify(mesh):
    # Use detected cylindrical wall as a candidate center. Scan three axial slices.
    if len(mesh.faces)>250000:return None
    candidates=[]
    for c in detect(mesh):
        if any(abs(c.axis@d.axis)>.999 and np.linalg.norm(np.cross(c.center-d.center,c.axis))<.06 for d in candidates):continue
        candidates.append(c)
    results=[]
    for c in candidates[:8]:
        z=(mesh.vertices-c.center)@c.axis;lo,hi=z.min(),z.max()
        if hi-lo<.4:continue
        tests=[periodic(radial_profile(mesh,c.center,c.axis,float(lo+(hi-lo)*q))) for q in (.25,.5,.75)]
        if any(t is None for t in tests):continue
        mid=tests[1];k=mid[0]
        if any(t[0]!=k or abs(np.angle(np.exp(1j*(t[1]-mid[1]))))>.25 or abs(t[3]-mid[3])>max(.1,.025*mid[3]) for t in tests):continue
        center=c.center+c.axis*(lo+hi)/2
        results.append(GearProfile(k,center,c.axis,mid[2],mid[3],mid[4]))
    if not results:return None
    # Conflicting equally plausible tooth counts are not reported as facts.
    if len({g.teeth for g in results})>1:return None
    return max(results,key=lambda g:g.depth)


def external_ratio(driver,follower):
    return -float(driver.teeth)/follower.teeth
