from i18n import t
import numpy as np
import trimesh

def solid(mesh):
    import manifold3d as md
    if not mesh.is_volume:
        raise ValueError(t('Modellen måste vara en sluten, korrekt orienterad solid.'))
    s = md.Manifold(md.Mesh(vert_properties=np.asarray(mesh.vertices, dtype=np.float32), tri_verts=np.asarray(mesh.faces, dtype=np.uint32)))
    if s.status() != md.Error.NoError:
        raise ValueError(str(s.status()))
    return s

def intersection(a, b):
    return intersection_solids(solid(a), solid(b))

def intersection_solids(a, b):
    s = a ^ b
    import manifold3d as md
    if s.status() != md.Error.NoError:
        raise ValueError(str(s.status()))
    if s.is_empty():
        return (0.0, None)
    m = s.to_mesh()
    return (max(0.0, float(s.volume())), trimesh.Trimesh(vertices=m.vert_properties[:, :3], faces=m.tri_verts, process=False))

def insertion(a, b, axis, step=0.25):
    from core import overlap
    axis = np.asarray(axis, dtype=float)
    axis /= np.linalg.norm(axis)
    ap = a.vertices @ axis
    bp = b.vertices @ axis
    lo = bp.min() - ap.max() - step
    hi = bp.max() - ap.min() + step
    n = int(np.ceil((hi - lo) / step)) + 1
    if n > 1000:
        raise ValueError(t('För många steg.'))
    sa, sb = (solid(a), solid(b))
    return [(float(d), float((sa.translate(tuple(axis * d)) ^ sb).volume())) for d in np.linspace(lo, hi, n)]
