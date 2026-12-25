"""Experimental outer convex approximation of validated STL solids.
Each leaf is cut by planes and replaced by its own hull. Hulls lie within
disjoint cutting cells. Excess volume is reported, not a local clearance bound.
"""
from dataclasses import dataclass
import heapq
import itertools
import numpy as np
from i18n import t

@dataclass
class Compound:
    pieces: list
    excess_mm3: float
    excess_fraction: float
    max_leaf_excess_mm3: float

def approximate(mesh, max_pieces=256, fraction=.008, leaf_excess=.075):
    import trimesh
    from solid import solid
    from manifold3d import Error
    source=solid(mesh)
    original=source.volume()
    if not np.isfinite(original) or original<=0:raise ValueError(t('Invalid closed solid'))
    counter=itertools.count()
    def leaf(s,depth):
        h=s.hull()
        if h.status()!=Error.NoError or h.is_empty():raise ValueError(t('Compound partition failed.'))
        volume=s.volume()
        e=max(0.,h.volume()-volume)
        return (s,h,e,depth)
    def split(item):
        s,h,e,depth=item
        bounds=np.array(s.bounding_box()).reshape(2,3)
        lengths=np.ptp(bounds,axis=0)
        candidates=[]
        # Plane choices should reduce hull inflation, not just leaf size.
        for axis in np.argsort(lengths)[::-1]:
            if lengths[axis]<.02:continue
            n=np.eye(3)[axis]
            for f in (.5,.25,.75):
                pos=bounds[0,axis]+lengths[axis]*f
                a,b=s.split_by_plane(n,pos)
                if any(x.status()!=Error.NoError or x.is_empty() or x.volume()<1e-7 for x in (a,b)):continue
                if abs(a.volume()+b.volume()-s.volume())>max(1e-5,s.volume()*2e-5):continue
                try:la,lb=leaf(a,depth+1),leaf(b,depth+1)
                except ValueError:continue
                score=la[2]+lb[2]+.025*max(la[2],lb[2])
                candidates.append((score,la,lb))
        return min(candidates,key=lambda x:x[0])[1:] if candidates else None
    first=leaf(source,0);heap=[(-first[2],next(counter),first)];total=first[2]
    while total>original*fraction or -heap[0][0]>leaf_excess:
        if len(heap)>=max_pieces:raise ValueError(t('Compound budget exceeded ({0} pieces; excess {1:.3f} mm³).',len(heap),total))
        _,_,node=heapq.heappop(heap)
        if node[3]>=24:raise ValueError(t('Compound partition failed.'))
        children=split(node)
        if children is None:raise ValueError(t('Compound partition failed.'))
        total-=node[2]
        for x in children:
            total+=x[2];heapq.heappush(heap,(-x[2],next(counter),x))
    pieces=[]
    for _,_,(_,h,_,_) in heap:
        m=h.to_mesh()
        p=trimesh.Trimesh(vertices=m.vert_properties[:,:3],faces=m.tri_verts,process=True)
        if not p.is_volume or not p.is_convex:raise ValueError(t('Compound partition failed.'))
        pieces.append(p)
    volume=sum(p.volume for p in pieces)
    if abs(volume-original-total)>max(1e-4,original*5e-5):raise ValueError(t('Compound partition failed.'))
    return Compound(pieces,max(0,volume-original),max(0,volume/original-1),-heap[0][0])
