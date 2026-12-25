"""Sampled rigid-body geometry; no forces, friction or automatic constraints."""
from i18n import t
from dataclasses import dataclass
from itertools import combinations
import math
import numpy as np
from core import overlap, rotation
from solid import solid, intersection_solids
VOLUME_EPS = 1e-06

@dataclass(frozen=True)
class Joint:
    axis: tuple
    pivot: tuple
    ratio: float

    def __post_init__(self):
        a, p = (np.asarray(self.axis, float), np.asarray(self.pivot, float))
        if a.shape != (3,) or p.shape != (3,) or (not np.isfinite(a).all()) or (not np.isfinite(p).all()) or (np.linalg.norm(a) == 0) or (not math.isfinite(self.ratio)):
            raise ValueError(t('Ogiltig axel, centrum eller utväxling.'))

def suggested_axis(mesh):
    """Only a bounding-box heuristic; values must be confirmed by the user."""
    dims = np.asarray(mesh.extents)
    scores = [abs(dims[j] - dims[k]) / max(dims[j], dims[k], 1e-12) for j, k in ((1, 2), (0, 2), (0, 1))]
    ranked = sorted(range(3), key=lambda i: scores[i])
    return 'XYZ'[ranked[0]] if scores[ranked[0]] < 0.05 and scores[ranked[1]] > 0.1 else 'Z'

def sample_angles(joints, turns=1, max_step=2, direction=1):
    if not 0 < turns <= 10 or not 0 < max_step <= 10 or direction not in (-1, 1):
        raise ValueError(t('Ogiltiga rörelseinställningar.'))
    if not joints or not any((abs(j.ratio) > 0 for j in joints.values())):
        raise ValueError(t('Välj minst en rörlig del.'))
    fastest = max(1.0, *(abs(j.ratio) for j in joints.values()))
    n = math.ceil(turns * 360 * fastest / max_step)
    if n > 20000:
        raise ValueError(t('För många mätpunkter. Minska antal varv eller öka vinkelsteget.'))
    return np.linspace(0, direction * turns * 360, n + 1)

class RotationRun:
    """Validate all input solids once; intersect all candidate pairs at every sample."""

    def __init__(self, meshes, joints, names=None):
        self.meshes = [m.copy() for m in meshes]
        self.joints = dict(joints)
        self.names = list(names or [str(i + 1) for i in range(len(meshes))])
        if not meshes or any((i < 0 or i >= len(meshes) for i in joints)):
            raise ValueError(t('Ogiltigt val av delar.'))
        self.solids = []
        for name, mesh in zip(self.names, self.meshes):
            try:
                self.solids.append(solid(mesh))
            except Exception as e:
                raise ValueError(f'{name}: {e}') from e

    def frame(self, angle):
        if not math.isfinite(angle):
            raise ValueError(t('Ogiltig vinkel.'))
        ms, ss = ([], [])
        for i, m in enumerate(self.meshes):
            j = self.joints.get(i)
            if j and j.ratio and angle:
                pos = m.copy().apply_transform(rotation(j.axis, j.pivot, angle * j.ratio))
                ms.append(pos)
                ss.append(solid(pos))
            else:
                ms.append(m)
                ss.append(self.solids[i])
        hits = []
        for i, j in combinations(range(len(ms)), 2):
            if overlap(ms[i], ms[j]):
                v, geom = intersection_solids(ss[i], ss[j])
                if v > VOLUME_EPS:
                    hits.append((i, j, v, geom))
        return (ms, hits)

def collision_parts(hits):
    return {i for a, b, v, _ in hits if v > VOLUME_EPS for i in (a, b)}
