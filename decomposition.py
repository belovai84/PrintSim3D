"""Conservative exact-profile decomposition for straight, two-plane Z extrusions.
No replacement of a concave gear by a single hull. Arbitrary concave 3D parts rejected.
"""
from i18n import t
import numpy as np
import trimesh
from collections import Counter

def extrusion_pieces(mesh, max_pieces=256):
    if not mesh.is_volume:raise ValueError(t("Invalid closed solid"))
    v=np.asarray(mesh.vertices);z=v[:,2];lo,hi=z.min(),z.max()
    tol=1e-6
    if hi-lo<tol or np.any(np.minimum(abs(z-lo),abs(z-hi))>tol):raise ValueError(t("Not a two-plane Z extrusion"))
    # Match XY vertices at both ends, preserving the original profile.
    xy,inv=np.unique(np.round(v[:,:2],6),axis=0,return_inverse=True)
    top=z>=(hi+lo)/2
    if set(inv[top])!=set(inv[~top]):raise ValueError(t("End profiles differ"))
    faces=mesh.faces
    tf=inv[faces[np.all(top[faces],axis=1)]]
    bf=inv[faces[np.all(~top[faces],axis=1)]]
    if not len(tf) or not len(bf):raise ValueError(t("Missing end faces"))
    def boundary(fs):
        counts=Counter(tuple(sorted((int(a),int(b)))) for f in fs for a,b in zip(f,np.roll(f,-1)))
        if any(n>2 for n in counts.values()):raise ValueError(t("Nonmanifold profile"))
        return {e for e,n in counts.items() if n==1}
    edges=boundary(tf)
    if edges!=boundary(bf):raise ValueError(t("End boundaries differ"))
    side=faces[~(np.all(top[faces],axis=1)|np.all(~top[faces],axis=1))]
    sidecount=Counter(tuple(sorted(set(inv[f]))) for f in side)
    if set(sidecount)!=edges or any(n!=2 for n in sidecount.values()):raise ValueError(t("Side walls are not vertical"))
    def signed(p):
        a=xy[p];return .5*float(np.sum(a[:,0]*np.roll(a[:,1],-1)-a[:,1]*np.roll(a[:,0],-1)))
    # STL cap triangulations can contain backwards triangles. Rebuild only
    # from the matching directed boundary, rather than filling the holes.
    import manifold3d
    directions={(int(a),int(b)) for f in tf for a,b in zip(f,np.roll(f,-1)) if tuple(sorted((int(a),int(b)))) in edges}
    nexts=dict(directions)
    if len(nexts)!=len(edges) or len(set(nexts.values()))!=len(edges):raise ValueError(t("Invalid boundary loops"))
    loops=[]
    while nexts:
        first=next(iter(nexts));p=[first];cur=nexts.pop(first)
        while cur!=first:
            if cur not in nexts:raise ValueError(t("Open boundary"))
            p.append(cur);cur=nexts.pop(cur)
        loops.append(p)
    flat=np.concatenate(loops)
    triangles=manifold3d.triangulate([xy[p] for p in loops],epsilon=1e-8,allow_convex=False)
    polys=[list(map(int,flat[f])) for f in triangles]
    if any(signed(p)<=1e-12 for p in polys):raise ValueError(t("Degenerate cap triangle"))
    if abs(sum(signed(p) for p in polys)*(hi-lo)-mesh.volume)>max(1e-5,mesh.volume*2e-6):raise ValueError(t("Cap volume mismatch"))
    def merge(a,b,u,w):
        k=a.index(u);l=b.index(w)
        aa=a[k:]+a[:k];bb=b[l:]+b[:l]
        if aa[1]!=w or bb[1]!=u:return
        p=aa[1:]+aa[:1]+bb[2:]
        if len(set(p))!=len(p):return
        pts=xy[p];d=np.roll(pts,-1,axis=0)-pts;dn=np.roll(d,-1,axis=0)
        cross=d[:,0]*dn[:,1]-d[:,1]*dn[:,0]
        if cross.min() < -1e-9:return
        # Avoid almost-collinear hull vertices and overlong polygons for robust contact.
        if len(p)>64:return
        if abs(signed(p)-signed(a)-signed(b))>1e-7:return
        return p
    while True:
        lookup={};merged={};used=set()
        for i,p in enumerate(polys):
            for u,w in zip(p,p[1:]+p[:1]):
                j=lookup.get((w,u))
                if j is not None and j not in used and i not in used:
                    q=merge(polys[j],p,w,u)
                    if q is not None:merged[j]=q;used.update((j,i));break
                lookup[(u,w)]=i
        if not merged:break
        polys=[merged[i] if i in merged else p for i,p in enumerate(polys) if i not in used or i in merged]
    if len(polys)>max_pieces:raise ValueError(t("Too many convex pieces ({0})",len(polys)))
    result=[]
    for p in polys:
        a=xy[p]
        verts=np.vstack((np.c_[a,np.full(len(a),lo)],np.c_[a,np.full(len(a),hi)]))
        m=trimesh.convex.convex_hull(verts)
        if abs(m.volume-signed(p)*(hi-lo))>max(1e-7,m.volume*2e-6):raise ValueError(t("Convex piece volume mismatch"))
        result.append(m)
    if abs(sum(m.volume for m in result)-mesh.volume)>max(1e-5,mesh.volume*2e-6):raise ValueError(t("Decomposition volume mismatch"))
    return result
