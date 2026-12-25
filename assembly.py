"""One moving part, one round mating feature, other imported parts fixed.
All proposals are checked at the final position and via sampled straight insertion.
No guarantee of continuous collision freedom, print fit, or assembly sequence.
"""
from i18n import t
from dataclasses import dataclass
import math
import numpy as np
import trimesh
import manifold3d as md
from features import detect, frame
from solid import solid
from simulation import VOLUME_EPS

@dataclass
class Match:
    moving: object
    fixed: object
    nominal: float
    conservative: float
    engaged: float

@dataclass
class Proposal:
    match: Match
    transform: np.ndarray
    overlap: float
    hit_parts: tuple
    paths: tuple
    flipped: bool
    offset: float
    twist: float

    @property
    def insertable(self):
        return self.overlap <= VOLUME_EPS and any((p[1] == 'free' for p in self.paths))

def matches(moving, fixed, max_gap):
    out = []
    for a in moving:
        for b in fixed:
            if a.kind == b.kind:
                continue
            hole, shaft = (a, b) if a.kind == 'hole' else (b, a)
            nominal = 2 * (hole.radius - shaft.radius)
            if -0.6 <= nominal <= max_gap:
                out.append(Match(a, b, nominal, 2 * (hole.minimum_radius - shaft.maximum_radius), min(a.length, b.length)))
    return out

def pose(m, flip=False, offset=0.0, twist=0.0):
    axis = m.fixed.axis
    aligned = trimesh.geometry.align_vectors(m.moving.axis, axis * (-1 if flip else 1))
    if aligned is None:
        raise ValueError(t('Kunde inte rikta in axeln.'))
    if twist:
        aligned = trimesh.transformations.rotation_matrix(np.deg2rad(twist), axis) @ aligned
    aligned[:3, 3] = m.fixed.center + offset * axis - aligned[:3, :3] @ m.moving.center
    return aligned

def vol(a, b):
    s = a ^ b
    if s.status() != md.Error.NoError:
        raise ValueError(t('Geometrimotorn kunde inte beräkna överlapp: ') + str(s.status()))
    return max(0.0, float(s.volume()))

class AssemblyCheck:

    def __init__(self, meshes, moving, target, names=None):
        if moving == target or not 0 <= moving < len(meshes) or (not 0 <= target < len(meshes)):
            raise ValueError(t('Välj två olika delar.'))
        self.meshes = meshes
        self.moving = moving
        self.target = target
        self.names = list(names or [str(i + 1) for i in range(len(meshes))])
        self.solids = []
        self._pulse = None
        self._checks = 0
        for name, mesh in zip(self.names, meshes):
            try:
                self.solids.append(solid(mesh))
            except Exception as e:
                raise ValueError(f'{name}: {e}') from e

    def hit(self, placed, msolid, shift=None, axis=None, indices=None):
        self._checks += 1
        if self._pulse and self._checks % 16 == 0 and (not self._pulse()):
            raise RuntimeError(t('Sökning avbruten.'))
        bounds = placed.bounds.copy()
        if shift is not None:
            bounds += shift * axis
            msolid = msolid.translate(tuple(shift * axis))
        total = 0.0
        which = []
        for j in indices if indices is not None else range(len(self.meshes)):
            if j == self.moving:
                continue
            fix = self.meshes[j].bounds
            if np.any(np.minimum(bounds[1], fix[1]) - np.maximum(bounds[0], fix[0]) < 0):
                continue
            v = vol(msolid, self.solids[j])
            if v > VOLUME_EPS:
                total += v
                which.append(j)
        return (total, tuple(which))

    def path(self, placed, msolid, axis, direction, step):
        u, v, a = frame(axis)
        basis = np.column_stack((u, v, a))
        p = placed.vertices @ basis
        lo = p.min(axis=0)
        hi = p.max(axis=0)
        far = 0.0
        indices = []
        for j, m in enumerate(self.meshes):
            if j == self.moving:
                continue
            q = m.vertices @ basis
            qlo = q.min(axis=0)
            qhi = q.max(axis=0)
            if np.any(np.minimum(hi[:2], qhi[:2]) - np.maximum(lo[:2], qlo[:2]) < 0):
                continue
            indices.append(j)
            dist = qhi[2] - lo[2] if direction > 0 else hi[2] - qlo[2]
            far = max(far, float(dist))
        far = max(step, far + step)
        n = math.ceil(far / step)
        if n > 1000:
            return (direction, 'limit', 0, None, direction * far)
        for k, d in enumerate(np.linspace(direction * far, 0, n + 1)):
            overlap, _ = self.hit(placed, msolid, float(d), a, indices)
            if overlap > VOLUME_EPS:
                return (direction, 'blocked', k + 1, float(d), direction * far)
        return (direction, 'free', n + 1, None, direction * far)

    def assess(self, match, transform, step, flip, offset, twist, paths=True):
        placed = self.meshes[self.moving].copy().apply_transform(transform)
        ms = self.solids[self.moving].transform(np.asarray(transform[:3, :], float))
        overlap, other = self.hit(placed, ms)
        path = tuple((self.path(placed, ms, match.fixed.axis, sign, step) for sign in (-1, 1))) if overlap <= VOLUME_EPS and paths else ()
        return Proposal(match, transform, overlap, other, path, flip, offset, twist)

    def search(self, min_gap=0.2, max_gap=1.0, step=0.25, progress=None, alternatives=1):
        if not 0 <= min_gap <= max_gap <= 3 or not 0.1 <= step <= 1:
            raise ValueError(t('Ogiltigt spel eller mätsteg.'))
        a, b = (detect(self.meshes[self.moving]), detect(self.meshes[self.target]))
        possible = matches(a, b, max_gap)
        rank = lambda m: (m.conservative < min_gap, abs(m.nominal - max(min_gap, 0.35)), -m.engaged)
        possible.sort(key=rank)
        possible = possible[:12]
        results = []
        for k, m in enumerate(possible):
            if progress and (not progress(k, len(possible))):
                return (a, b, results, True)
            self._pulse = (lambda: progress(k, len(possible))) if progress else None
            delta = abs(m.moving.length - m.fixed.length) / 2
            offsets = [0.0] if delta < 0.03 else [0.0, delta, -delta]
            tested = []
            for twist in (0.0, 90.0, 180.0, 270.0):
                for flip in (False, True):
                    for offset in offsets:
                        transform = pose(m, flip, offset, twist)
                        p = self.assess(m, transform, step, flip, offset, twist, False)
                        tested.append(p)
                free = [p for p in tested if p.overlap <= VOLUME_EPS and (not p.paths)]
                free.sort(key=lambda p: (abs(p.offset), p.flipped, np.linalg.norm(p.transform[:3, :3] - np.eye(3))))
                for p in free[:6]:
                    if m.conservative < 0:
                        break
                    q = self.assess(m, p.transform, step, p.flipped, p.offset, p.twist, True)
                    p.paths = q.paths
                    if sum((q.insertable for q in tested)) >= alternatives:
                        break
                if sum((q.insertable for q in tested)) >= alternatives:
                    break
            tested.sort(key=lambda p: (not p.insertable, p.overlap > VOLUME_EPS, not bool(p.paths), p.overlap, abs(p.offset), p.flipped))
            if tested:
                valid = [p for p in tested if p.insertable]
                distinct = []
                for p in valid:
                    if not any((np.allclose(p.transform, q.transform, atol=1e-06) for q in distinct)):
                        distinct.append(p)
                results.extend(distinct[:alternatives] or [tested[0]])
        results.sort(key=lambda p: (not p.insertable, p.overlap > VOLUME_EPS, p.match.conservative < min_gap, abs(p.match.nominal - max(min_gap, 0.35)), -p.match.engaged, p.overlap))
        self._pulse = None
        return (a, b, results, False)
