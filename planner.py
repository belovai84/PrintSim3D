"""Bounded multi-part assembly planning, using the existing volume/straight insertion engine.
Unplaced parts are off the assembly table; they are not physical obstacles yet.
"""
from i18n import t
from dataclasses import dataclass
import numpy as np
from features import detect
from assembly import AssemblyCheck, matches
from solid import solid
from simulation import RotationRun

@dataclass(frozen=True)
class Step:
    moving: int
    target: int
    transform: np.ndarray
    axis: np.ndarray
    start: float
    samples: int
    clearance: float
    engaged: float

@dataclass
class Plan:
    anchor: int
    count: int
    steps: tuple
    attempts: int
    limited: bool = False
    cancelled: bool = False

    @property
    def installed(self):
        return (self.anchor,) + tuple((s.moving for s in self.steps))

    @property
    def complete(self):
        return len(self.installed) == self.count and (not self.cancelled)

    @property
    def unplaced(self):
        return tuple((i for i in range(self.count) if i not in self.installed))

    def transforms(self):
        ts = {self.anchor: np.eye(4)}
        ts.update({s.moving: s.transform for s in self.steps})
        return ts

    def final(self, meshes):
        return [m.copy().apply_transform(self.transforms().get(i, np.eye(4))) for i, m in enumerate(meshes)]

class PlanCancelled(Exception):
    pass

def plan_assembly(meshes, anchor, min_gap=0.2, max_gap=1.0, step=0.25, max_attempts=36, progress=None):
    n = len(meshes)
    if not 2 <= n <= 8 or anchor < 0 or anchor >= n:
        raise ValueError(t('Välj en fast basdel och importera 2–8 delar.'))
    if not 0 <= min_gap <= max_gap <= 3 or not 0.1 <= step <= 1:
        raise ValueError(t('Ogiltigt spel eller mätsteg.'))
    base = [m.copy() for m in meshes]
    features = []
    for i, m in enumerate(base):
        if progress and (not progress(0, max_attempts)):
            return Plan(anchor, n, (), 0, cancelled=True)
        solid(m)
        features.append(detect(m))
    attempts = 0
    best = ()
    limited = False
    seen = set()

    def search(steps, placed):
        nonlocal attempts, best, limited
        if len(steps) > len(best):
            best = steps
        if len(placed) == n:
            return steps
        key = tuple(((i, tuple(np.round(t, 4).ravel())) for i, t in sorted(placed.items())))
        if key in seen:
            return None
        seen.add(key)
        options = []
        for moving in range(n):
            if moving in placed:
                continue
            for target in placed:
                ms = matches(features[moving], features[target], max_gap)
                valid = [x for x in ms if x.conservative >= min_gap]
                if valid:
                    v = min(valid, key=lambda x: (abs(x.nominal - max(min_gap, 0.35)), -x.engaged))
                    options.append((abs(v.nominal - max(min_gap, 0.35)), -v.engaged, moving, target))
        for _, __, moving, target in sorted(options):
            if attempts >= max_attempts:
                limited = True
                return None
            attempts += 1
            if progress and (not progress(attempts, max_attempts)):
                raise PlanCancelled()
            ids = list(placed) + [moving]
            world = [base[i].copy().apply_transform(placed[i]) if i in placed else base[i] for i in ids]
            check = AssemblyCheck(world, len(ids) - 1, ids.index(target))

            def pulse(k, total):
                if progress and (not progress(attempts, max_attempts)):
                    raise PlanCancelled()
                return True
            _, __, proposals, cancel = check.search(min_gap, max_gap, step, pulse, alternatives=3)
            if cancel:
                raise PlanCancelled()
            good = [p for p in proposals if p.insertable and p.match.conservative >= min_gap]
            for p in good[:4]:
                path = min((x for x in p.paths if x[1] == 'free'), key=lambda x: x[2])
                s = Step(moving, target, p.transform.copy(), p.match.fixed.axis.copy(), float(path[4]), int(path[2]), p.match.conservative, p.match.engaged)
                next_placed = {**placed, moving: s.transform}
                result = search(steps + (s,), next_placed)
                if result is not None:
                    return result
        return None
    try:
        out = search((), {anchor: np.eye(4)})
    except PlanCancelled:
        return Plan(anchor, n, best, attempts, limited, True)
    p = Plan(anchor, n, out if out is not None else best, attempts, limited)
    if p.complete:
        _, hits = RotationRun(p.final(base), {}).frame(0)
        if hits:
            raise ValueError(t('Slutkontrollen hittade överlapp. Planen används inte.'))
    return p

def animation_frames(plan, meshes, max_display=33):
    """Display a subset of the exact checked positions; no pending parts are shown.
    Starting alignment/handling is outside the simulated path."""
    installed = [plan.anchor]
    placed = {plan.anchor: meshes[plan.anchor]}
    for k, s in enumerate(plan.steps):
        final = meshes[s.moving].copy().apply_transform(s.transform)
        indices = np.unique(np.linspace(0, s.samples - 1, min(max_display, s.samples)).round().astype(int))
        offsets = np.linspace(s.start, 0, s.samples)
        for i in indices:
            moving = final.copy().apply_translation(s.axis * offsets[i])
            ids = installed + [s.moving]
            yield (k, int(i), s.samples, ids, [placed[j] for j in installed] + [moving])
        installed.append(s.moving)
        placed[s.moving] = final
