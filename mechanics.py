"""Rigid geometric assembly and prescribed motion; not a dynamics solver."""
from itertools import combinations
import numpy as np
import trimesh
from core import overlap, rotation

def pairs(meshes, intersect):
    return [(i,j,*intersect(meshes[i],meshes[j])) for i,j in combinations(range(len(meshes)),2) if overlap(meshes[i],meshes[j])]

def coaxial_candidate(moving, fixed, axis=2, offset=0.):
    # Align bounding-box centers transversely; axial offset is user supplied.
    delta=fixed.bounds.mean(axis=0)-moving.bounds.mean(axis=0)
    delta[axis]=offset
    return trimesh.transformations.translation_matrix(delta)

def ratchet_poses():
    # Known CAD reference positions, not inferred from arbitrary STL geometry.
    return {'01_drivaxel.stl':trimesh.transformations.translation_matrix([0,0,-2]),
            '03_testbas.stl':np.eye(4),
            '02_hjul.stl':trimesh.transformations.translation_matrix([0,0,3.4]),
            '04_sparr.stl':trimesh.transformations.translation_matrix([0,0,6]) @ rotation([0,1,0],[0,0,0],180)}

def motion(meshes, joints, angle):
    return [m.copy().apply_transform(rotation(*joints[i][:2],angle*joints[i][2])) if i in joints else m.copy() for i,m in enumerate(meshes)]
