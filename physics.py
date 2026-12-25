"""Small rigid-body contact experiment using MuJoCo, with SI units.
Convex solids and bounded straight-profile decompositions.
"""
from i18n import t
from dataclasses import dataclass
import math
import numpy as np
from xml.etree import ElementTree as ET

@dataclass(frozen=True)
class Hinge:
    part: int
    axis: tuple
    pivot_mm: tuple
    torque_nmm: float = 0.0
    bearing_friction_nmm: float = 0.0

def convex_fraction(mesh):
    if not mesh.is_volume:
        return 0.0
    try:return float(mesh.volume / mesh.convex_hull.volume)
    except Exception:return 0.

def convex_issues(meshes, tolerance=0.9999):
    return [(i,v) for i,m in enumerate(meshes) if (v:=convex_fraction(m))<tolerance]

def collision_geometry(mesh, allow_concave=False):
    if convex_fraction(mesh)>=0.9999:
        return [mesh]
    if not allow_concave:
        raise ValueError(t('Non-convex or invalid STL: '))
    from decomposition import extrusion_pieces
    return extrusion_pieces(mesh, max_pieces=160)

def prepare_geometry(meshes,allow_concave=False,advanced=False):
    from compound import Compound,approximate
    result=[]
    for m in meshes:
        try:
            pieces=collision_geometry(m,allow_concave)
            result.append(Compound(pieces,0.,0.,0.))
        except ValueError:
            if not (allow_concave and advanced):raise
            result.append(approximate(m,max_pieces=384,fraction=.02,leaf_excess=.2))
    if sum(len(r.pieces) for r in result)>(768 if advanced else 320):raise ValueError(t("Too many collision pieces."))
    return result

def initial_hits(meshes):
    from simulation import RotationRun
    return RotationRun(meshes,{}).frame(0)[1]

def proxy_hits(geometry):
    # Union only once per part. Hulls stay inside disjoint cut cells; no
    # approximation is allowed to create initial contact penetration.
    from itertools import combinations
    from solid import solid,intersection_solids
    from manifold3d import Manifold,OpType,Error
    proxies=[]
    for g in geometry:
        union=Manifold.batch_boolean([solid(p) for p in g.pieces],OpType.Add)
        if union.status()!=Error.NoError:raise ValueError(t('Compound partition failed.'))
        proxies.append(union)
    hits=[]
    for i,j in combinations(range(len(proxies)),2):
        v,_=intersection_solids(proxies[i],proxies[j])
        if v>1e-6:hits.append((i,j,v))
    return hits

def simulate(meshes, hinges, *, allow_concave=False, advanced=False, friction=0.3, density=1240.0, duration=0.25, dt=0.0001):
    """Applied constant torque, actual dynamic hinge motion; no prescribed ratio.
    Contact forces are solver estimates, not measured loads. Inputs mm/Nmm and
    kg/m³; outputs seconds, degrees and N. Zero gravity, ideal fixed hinge.
    """
    import mujoco
    if not 2 <= len(meshes) <= 8 or not 1 <= len(hinges) <= 2:
        raise ValueError(t('Use 2–8 parts and 1–2 moving hinges.'))
    if not all((math.isfinite(x) for x in (friction, density, duration, dt))) or not (0 <= friction <= 2 and 100 <= density <= 20000 and (0 < duration <= 2) and (1e-05 <= dt <= 0.001) and (duration / dt <= 20000)):
        raise ValueError(t('Invalid physics settings.'))
    issues = convex_issues(meshes)
    if issues and not allow_concave:
        raise ValueError(t('Non-convex or invalid STL: ') + ', '.join((f'#{i + 1} ({v:.1%})' for i, v in issues)) + t('. Convex collision would erase details.'))
    hits=initial_hits(meshes)
    if hits:
        details=', '.join(f'#{i+1}/#{j+1}: {v:.6f} mm³' for i,j,v,_ in hits)
        raise ValueError(t('Initial STL geometry overlaps; assemble without overlap first.')+' '+details)
    geometry=prepare_geometry(meshes,allow_concave,advanced)
    pieces=[g.pieces for g in geometry]
    if any(g.excess_mm3>0 for g in geometry):
        hits=proxy_hits(geometry)
        if hits:
            details=', '.join(f'#{i+1}/#{j+1}: {v:.6f} mm³' for i,j,v in hits)
            raise ValueError(t('Approximate collision geometry overlaps at start; no physics result.')+' '+details)
    hmap = {h.part: h for h in hinges}
    if len(hmap) != len(hinges) or not all((0 <= i < len(meshes) for i in hmap)):
        raise ValueError(t('Invalid moving part.'))
    root = ET.Element('mujoco', model='PrintSim')
    ET.SubElement(root, 'compiler', angle='radian', autolimits='true')
    ET.SubElement(root, 'option', timestep=str(dt), gravity='0 0 0', integrator='implicitfast', iterations='100', tolerance='1e-10')
    if any(len(p)>1 for p in pieces):
        root.find('option').set('solver','PGS')
        ET.SubElement(root.find('option'),'flag',nativeccd='disable')
    asset = ET.SubElement(root, 'asset')
    world = ET.SubElement(root, 'worldbody')
    fmt = lambda vs: ' '.join((f'{v:.12g}' for v in vs))
    for i, m in enumerate(meshes):
        h = hmap.get(i)
        pivot = np.zeros(3) if h is None else np.asarray(h.pivot_mm, float)
        if pivot.shape != (3,) or not np.isfinite(pivot).all():
            raise ValueError(t('Invalid pivot.'))
        if h is None:
            pivot = m.bounds.mean(axis=0)
        body = ET.SubElement(world, 'body', name=f'b{i}', pos=fmt(pivot * 0.001))
        if h:
            if geometry[i].excess_mm3>0:
                # STL mass and inertia in SI; inertia about actual center of mass.
                mass=float(m.volume)*1e-9*density
                I=np.asarray(m.moment_inertia)*1e-15*density
                center=(np.asarray(m.center_mass)-pivot)*.001
                if mass<=0 or np.linalg.eigvalsh(I).min()<=0:raise ValueError(t('Invalid closed solid'))
                ET.SubElement(body,'inertial',pos=fmt(center),mass=str(mass),fullinertia=fmt([I[0,0],I[1,1],I[2,2],I[0,1],I[0,2],I[1,2]]))
            a = np.asarray(h.axis, float)
            if a.shape != (3,) or not np.isfinite(a).all() or np.linalg.norm(a) < 1e-12 or (not math.isfinite(h.torque_nmm)) or (not 0 <= h.bearing_friction_nmm <= 100) or (abs(h.torque_nmm) > 100):
                raise ValueError(t('Invalid hinge or torque.'))
            ET.SubElement(body, 'joint', name=f'j{i}', type='hinge', axis=fmt(a / np.linalg.norm(a)), frictionloss=str(h.bearing_friction_nmm * 0.001), damping='1e-8')
        for j,piece in enumerate(pieces[i]):
            verts = (piece.vertices - pivot) * 0.001
            name=f'm{i}_{j}'
            ET.SubElement(asset, 'mesh', name=name, vertex=fmt(verts.ravel()), face=' '.join(map(str, piece.faces.ravel())))
            ET.SubElement(body, 'geom', name=f'g{i}_{j}', type='mesh', mesh=name, density=str(density), friction=f'{friction} 0 0', condim='3' if friction else '1', solref='0.003 1' if any(len(p)>1 for p in pieces) else '0.0005 1', solimp='0.95 0.99 0.001', margin='0')
    model = mujoco.MjModel.from_xml_string(ET.tostring(root, encoding='unicode'))
    data = mujoco.MjData(model)
    joints = [model.joint(f'j{h.part}').id for h in hinges]
    qids = [int(model.jnt_qposadr[j]) for j in joints]
    dids = [int(model.jnt_dofadr[j]) for j in joints]
    for h, d in zip(hinges, dids):
        data.qfrc_applied[d] = h.torque_nmm * 0.001
    n = math.ceil(duration / dt)
    stride = max(1, n // 300)
    rows = []
    contact_frames=[]
    peak_contact_force=0.0
    peak_normal = peak_tangent = 0.0
    peak_penetration = 0.0
    contact_steps = 0
    peak_reaction = np.zeros(len(hinges))
    for k in range(n + 1):
        mujoco.mj_forward(model, data)
        normal = tangent = 0.0
        pen = 0.0
        force = np.zeros(6)
        sampled=(k % stride == 0 or k == n)
        vectors=[]
        for j in range(data.ncon):
            mujoco.mj_contactForce(model, data, j, force)
            normal += max(0.0, float(force[0]))
            # MuJoCo contact-frame force on geom2; frame rows are world basis.
            if sampled and force[0]>1e-8:
                contact=data.contact[j]
                world_force=np.asarray(contact.frame).reshape(3,3).T @ force[:3]
                mag=float(np.linalg.norm(world_force))
                if np.isfinite(mag) and mag>1e-8:
                    vectors.append((np.asarray(contact.pos).copy()*1000,world_force.copy(),mag))
                    peak_contact_force=max(peak_contact_force,mag)
            tangent += float(np.linalg.norm(force[1:3]))
            pen = max(pen, -float(data.contact[j].dist) * 1000)
        reaction = np.abs(data.qfrc_constraint[dids]) * 1000
        if not np.isfinite(data.qpos).all() or not np.isfinite(data.qvel).all() or (not np.isfinite([normal, tangent, pen, *reaction]).all()):
            raise RuntimeError(t('Numerical instability.'))
        peak_reaction = np.maximum(peak_reaction, reaction)
        peak_normal = max(peak_normal, normal)
        peak_tangent = max(peak_tangent, tangent)
        peak_penetration = max(peak_penetration, pen)
        contact_steps += int(normal > 1e-08)
        if sampled:
            contact_frames.append(sorted(vectors,key=lambda a:a[2],reverse=True)[:6])
            rows.append([float(data.time), *np.degrees(data.qpos[qids]), normal, tangent, pen])
        if k < n:
            mujoco.mj_step(model, data)
    if any((w.number for w in data.warning)):
        raise RuntimeError(t('MuJoCo reported a numerical warning; no result accepted.'))
    return dict(contact_frames=contact_frames,peak_contact_force=peak_contact_force,excess_mm3=[g.excess_mm3 for g in geometry], piece_counts=list(map(len,pieces)), rows=np.array(rows), hinges=hinges, peak_normal=peak_normal, peak_tangent=peak_tangent, peak_penetration=peak_penetration, contact_steps=contact_steps, peak_reaction=peak_reaction, steps=n + 1, dt=dt, version=mujoco.__version__)
