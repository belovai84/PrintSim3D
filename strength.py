"""Linear Euler–Bernoulli beam FEM, SI-compatible N/mm/MPa system.
Not a 3D STL stress solution. Cantilever with tip force, axial force, circular torsion.
"""
from i18n import t
import math
import numpy as np

def beam(length, width, height, young, limit, force, axial=0.0, torque=0.0, shape='rect', poisson=0.35, elements=12):
    values = (length, width, height, young, limit, force, axial, torque, poisson)
    if not all((math.isfinite(x) for x in values)) or min(length, width, height, young, limit) <= 0 or (not 0 <= poisson < 0.5) or (not 1 <= elements <= 60):
        raise ValueError(t('Invalid beam parameters.'))
    if shape == 'round':
        area = math.pi * width ** 2 / 4
        inertia = math.pi * width ** 4 / 64
        c = width / 2
        J = 2 * inertia
        h = width
    elif shape == 'rect':
        area = width * height
        inertia = width * height ** 3 / 12
        c = height / 2
        J = None
        h = height
        if torque:
            raise ValueError(t('Torsion is supported only for solid circular sections.'))
    else:
        raise ValueError(t('Invalid section.'))
    if length / max(width, h) < 5:
        raise ValueError(t('Beam is too short/thick for this slender-beam model (L/max section ≥ 5).'))
    n = elements
    le = length / n
    K = np.zeros((2 * n + 2, 2 * n + 2))
    F = np.zeros(2 * n + 2)
    F[-2] = force
    k = young * inertia / le ** 3 * np.array([[12, 6 * le, -12, 6 * le], [6 * le, 4 * le ** 2, -6 * le, 2 * le ** 2], [-12, -6 * le, 12, -6 * le], [6 * le, 2 * le ** 2, -6 * le, 4 * le ** 2]])
    for i in range(n):
        K[2 * i:2 * i + 4, 2 * i:2 * i + 4] += k
    u = np.zeros(len(F))
    u[2:] = np.linalg.solve(K[2:, 2:], F[2:])
    reaction = K @ u - F
    bending = abs(force) * length * c / inertia
    normal = abs(axial) / area + bending
    shear = abs(torque) * c / J if J else 0
    transverse = abs(force) / area * (4 / 3 if shape == 'round' else 1.5)
    von = math.sqrt(normal ** 2 + 3 * (shear + transverse) ** 2)
    twist = torque * length / (young / (2 * (1 + poisson)) * J) if J else 0.0
    return dict(x=np.linspace(0, length, n + 1), deflection=u[::2], tip=float(u[-2]), axial_extension=axial * length / (young * area), twist_deg=math.degrees(twist), bending=bending, normal=normal, torsion_shear=shear, transverse_shear=transverse, stress=von, factor=limit / von if von else math.inf, reaction=float(reaction[0]), moment=float(reaction[1]), small_deflection=abs(u[-2]) / length <= 0.05, area=area)
