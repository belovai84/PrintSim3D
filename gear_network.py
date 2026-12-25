"""Experimental parallel external gear graph. Tooth-profile/actual meshing is not inferred.
Candidate edges require geometric proximity, approximate module agreement and overlapping axial spans.
"""
from dataclasses import dataclass
from collections import deque
import numpy as np
from gears import identify

@dataclass(frozen=True)
class Edge:
    a:int
    b:int
    ratio:float
    distance:float
    expected:float
    overlap:float


def candidates(meshes,profiles=None):
    g=list(profiles) if profiles is not None else [identify(m) for m in meshes];edges=[]
    for i,a in enumerate(g):
        if a is None:continue
        for j in range(i+1,len(g)):
            b=g[j]
            if b is None:continue
            dot=float(a.axis@b.axis)
            if abs(dot)<.999:continue
            ma,mb=a.module_estimate,b.module_estimate
            if abs(ma-mb)>max(.025,.065*max(ma,mb)):continue
            d=float(np.linalg.norm(np.cross(b.center-a.center,a.axis)));expected=(ma*a.teeth+mb*b.teeth)/2
            if abs(d-expected)>max(.15,.18*max(ma,mb)):continue
            if d>=a.outer_radius+b.outer_radius-.01:continue
            ap=meshes[i].vertices@a.axis;bp=meshes[j].vertices@a.axis;span=min(ap.max(),bp.max())-max(ap.min(),bp.min())
            if span<max(.3,.2*min(np.ptp(ap),np.ptp(bp))):continue
            edges.append(Edge(i,j,-a.teeth/b.teeth*(1 if dot>0 else -1),d,expected,float(span)))
    return g,edges


def propagate(count,edges,driver):
    adj=[[] for _ in range(count)]
    for e in edges:
        adj[e.a].append((e.b,e.ratio));adj[e.b].append((e.a,1/e.ratio))
    ratios={driver:1.};queue=deque([driver]);conflicts=[]
    while queue:
        i=queue.popleft()
        for j,r in adj[i]:
            proposed=ratios[i]*r
            if j in ratios:
                if not np.isclose(ratios[j],proposed,rtol=1e-6,atol=1e-8):conflicts.append((i,j))
            else:ratios[j]=proposed;queue.append(j)
    return ratios,conflicts


def direction_arrow(joint,mesh,forward=1):
    """Arc and tangent direction using actual joint axis and signed speed."""
    from features import frame
    a=np.asarray(joint.axis,float);a/=np.linalg.norm(a);p=np.asarray(joint.pivot,float)
    # Use a basis whose cross product is the actual signed axis, not the canonical sign.
    ref=np.eye(3)[np.argmin(abs(a))];u=np.cross(a,ref);u/=np.linalg.norm(u);v=np.cross(a,u)
    delta=mesh.vertices-p;axial=delta@a;radii=np.linalg.norm(delta-axial[:,None]*a,axis=1);radius=max(.5,float(max(radii))*1.12)
    center=p+a*(float(axial.max())+.35)
    s=1 if joint.ratio*forward>0 else -1;theta=np.linspace(0,s*1.6*np.pi,34)
    pts=center+radius*(np.cos(theta)[:,None]*u+np.sin(theta)[:,None]*v)
    tangent=s*(-np.sin(theta[-1])*u+np.cos(theta[-1])*v)
    return pts,tangent,radius
