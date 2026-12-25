"""Conservative detection of complete faceted cylindrical walls in a closed STL.
Not a CAD feature tree: partial cylinders, threads, D-bores and toothed walls may be missed.
"""
from i18n import t
from dataclasses import dataclass
import numpy as np

@dataclass(frozen=True)
class Cylinder:
    kind: str
    center: np.ndarray
    axis: np.ndarray
    radius: float
    minimum_radius: float
    maximum_radius: float
    length: float
    error: float
    sectors: int

    @property
    def diameter(self):
        return 2 * self.radius

def canonical(v):
    v = np.asarray(v, dtype=float)
    v = v / np.linalg.norm(v)
    return -v if v[np.argmax(abs(v))] < 0 else v

def frame(axis):
    a = canonical(axis)
    ref = np.eye(3)[np.argmin(abs(a))]
    u = np.cross(a, ref)
    u /= np.linalg.norm(u)
    v = np.cross(a, u)
    return (u, v, a)

def axis_candidates(mesh):
    pairs = mesh.face_adjacency
    if not len(pairs):
        return list(np.eye(3))
    n = mesh.face_normals
    a, b = (n[pairs[:, 0]], n[pairs[:, 1]])
    dots = np.einsum('ij,ij->i', a, b)
    mask = (dots > np.cos(np.deg2rad(50))) & (dots < np.cos(np.deg2rad(0.3)))
    axes = np.cross(a[mask], b[mask])
    edges = mesh.face_adjacency_edges[mask]
    if not len(axes):
        return list(np.eye(3))
    axes /= np.linalg.norm(axes, axis=1)[:, None]
    k = np.argmax(abs(axes), axis=1)
    axes *= np.where(axes[np.arange(len(axes)), k] < 0, -1.0, 1.0)[:, None]
    lengths = np.linalg.norm(mesh.vertices[edges[:, 1]] - mesh.vertices[edges[:, 0]], axis=1)
    keys = np.round(axes, 2)
    _, inv = np.unique(keys, axis=0, return_inverse=True)
    cnt = np.bincount(inv, weights=lengths)
    sums = np.zeros((len(cnt), 3))
    np.add.at(sums, inv, axes * lengths[:, None])
    result = list(np.eye(3))
    cos = np.cos(np.deg2rad(0.1))
    for i in np.argsort(cnt)[::-1]:
        if cnt[i] <= 0:
            continue
        axis = canonical(sums[i])
        if any((abs(axis @ v) > cos for v in result)):
            continue
        result.append(axis)
        if len(result) >= 15:
            break
    return result

def walls(mesh, axis):
    n = mesh.face_normals
    f = mesh.faces
    p = mesh.face_adjacency
    eligible = abs(n @ axis) < 0.025
    pairs = p[eligible[p[:, 0]] & eligible[p[:, 1]] & (np.einsum('ij,ij->i', n[p[:, 0]], n[p[:, 1]]) > np.cos(np.deg2rad(50)))]
    parent = {int(i): int(i) for i in np.flatnonzero(eligible)}

    def root(i):
        while parent[i] != i:
            parent[i] = parent[parent[i]]
            i = parent[i]
        return i
    for a, b in pairs:
        ra, rb = (root(int(a)), root(int(b)))
        parent[rb] = ra
    groups = {}
    for i in parent:
        groups.setdefault(root(i), []).append(i)
    for ids in groups.values():
        if len(ids) >= 16:
            yield np.asarray(ids, int)

def fit_wall(mesh, ids, axis):
    u, v, a = frame(axis)
    vertices = mesh.vertices[np.unique(mesh.faces[ids])]
    xyz = vertices @ np.column_stack((u, v, a))
    xy = xyz[:, :2]
    z = xyz[:, 2]
    length = float(np.ptp(z))
    if length < 0.3:
        return None
    mean = xy.mean(axis=0)
    q = xy - mean
    A = np.column_stack((2 * q, np.ones(len(q))))
    b = np.einsum('ij,ij->i', q, q)
    coeff, _, rank, _ = np.linalg.lstsq(A, b, rcond=None)
    if rank < 3:
        return None
    center = mean + coeff[:2]
    radial = xy - center
    radii = np.linalg.norm(radial, axis=1)
    r = float(np.median(radii))
    if r < 0.3:
        return None
    error = float(max(abs(radii - r)))
    if error > max(0.025, r * 0.008):
        return None
    theta = np.sort(np.mod(np.arctan2(radial[:, 1], radial[:, 0]), 2 * np.pi))
    gaps = np.diff(np.r_[theta, theta[0] + 2 * np.pi])
    sectors = int(np.sum(gaps > np.deg2rad(0.005)))
    if sectors < 12 or max(gaps) > np.deg2rad(38):
        return None
    face_centers = mesh.triangles_center[ids]
    projected = face_centers @ np.column_stack((u, v)) - center
    directions = projected / np.maximum(np.linalg.norm(projected, axis=1)[:, None], 1e-12)
    n = mesh.face_normals[ids] @ np.column_stack((u, v))
    dots = np.einsum('ij,ij->i', directions, n)
    sign = 1 if np.median(dots) > 0 else -1
    if np.min(sign * dots) < 0.94:
        return None
    inner = float(np.min(abs(np.einsum('ij,ij->i', projected, n))))
    world = u * center[0] + v * center[1] + a * (z.min() + z.max()) / 2
    return Cylinder('shaft' if sign > 0 else 'hole', world, a, r, inner, float(max(radii)), length, error, sectors)

def detect(mesh):
    if mesh.is_empty or not mesh.is_volume:
        return []
    if len(mesh.faces) > 250000:
        raise ValueError(t('För många trianglar för cylinderdetektering (max 250 000 per del).'))
    found = []
    for a in axis_candidates(mesh):
        for ids in walls(mesh, a):
            c = fit_wall(mesh, ids, a)
            if c is None:
                continue
            duplicate = next((i for i, d in enumerate(found) if c.kind == d.kind and abs(c.axis @ d.axis) > 0.999 and (np.linalg.norm(c.center - d.center) < 0.08) and (abs(c.radius - d.radius) < 0.04) and (abs(c.length - d.length) < 0.08)), None)
            if duplicate is not None:
                if c.error < found[duplicate].error:
                    found[duplicate] = c
                continue
            found.append(c)
    return sorted(found, key=lambda c: (c.kind, -c.length, c.radius))

def describe(c):
    return t('{0} Ø{1:.3f} × {2:.3f} mm', t('Axelyta') if c.kind == 'shaft' else t('Hål'), c.diameter, c.length)
