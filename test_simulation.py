import unittest
from pathlib import Path
import numpy as np
import trimesh
from colors import part_color,COLLISION
from core import load
from simulation import Joint, RotationRun, sample_angles, collision_parts
from mechanics import ratchet_poses

HERE=Path(__file__).parent
Z=(0,0,1)
O=(0,0,0)

class SimulationTests(unittest.TestCase):
    def test_colors(self):
        colors=[part_color(i) for i in range(40)]
        self.assertEqual(len(set(colors)),len(colors))
        self.assertNotIn(COLLISION,colors)
    def test_rotating_arm(self):
        meshes=[load(p) for p in sorted((HERE/'examples/motion').glob('*.stl'))]
        j={0:Joint(Z,O,1)}; run=RotationRun(meshes,j)
        self.assertEqual(run.frame(0)[1],[])
        for angle in sample_angles(j):
            _,hits=run.frame(float(angle))
            if hits: break
        self.assertAlmostEqual(angle,68)
        self.assertEqual(collision_parts(hits),{0,1})
        self.assertGreater(hits[0][2],0)
    def test_ratchet_initial_collision(self):
        poses=ratchet_poses(); m=[load(HERE/'examples/assembly'/p).apply_transform(t) for p,t in poses.items()]
        _,hits=RotationRun(m,{},list(poses)).frame(0)
        self.assertEqual([(i,j) for i,j,_,_ in hits],[(0,2),(2,3)])
        self.assertAlmostEqual(hits[0][2],4.7562,places=4)
        self.assertAlmostEqual(hits[1][2],.089068,places=5)
    def test_containment_and_separation(self):
        a=trimesh.creation.box(extents=[4,4,4]); b=trimesh.creation.box(); c=b.copy().apply_translation([10,0,0]); d=c.copy().apply_translation([10,0,0]);
        _,hits=RotationRun([a,b,c,d],{}).frame(0)
        self.assertEqual(len(hits),1); self.assertAlmostEqual(hits[0][2],1)
    def test_reverse_and_ratios(self):
        a=trimesh.creation.box().apply_translation([5,0,0]); b=a.copy().apply_translation([5,0,0]); c=a.copy().apply_translation([20,0,0]);
        j={0:Joint(Z,O,1),1:Joint(Z,O,-.5)}; run=RotationRun([a,b,c],j)
        ms,_=run.frame(-90); np.testing.assert_allclose(ms[0].centroid,[0,-5,0],atol=1e-8); np.testing.assert_allclose(ms[1].centroid,[10/np.sqrt(2),10/np.sqrt(2),0],atol=1e-8); np.testing.assert_allclose(ms[2].centroid,c.centroid)
        angles=sample_angles({0:Joint(Z,O,1),1:Joint(Z,O,-3)},max_step=2,direction=-1); self.assertEqual(angles[0],0); self.assertEqual(angles[-1],-360); self.assertLessEqual(max(abs(np.diff(angles)))*3,2+1e-10)
    def test_invalid_mesh(self):
        m=trimesh.creation.box(); m.update_faces(np.arange(len(m.faces)-1));
        with self.assertRaisesRegex(ValueError,'broken'): RotationRun([m],{},['broken'])
    def test_zero_joint(self):
        with self.assertRaises(ValueError):Joint((0,0,0),O,1)
        with self.assertRaises(ValueError):sample_angles({0:Joint(Z,O,0)})
    def test_touching_only(self):
        a=trimesh.creation.box(); b=a.copy().apply_translation([1,0,0]); self.assertEqual(RotationRun([a,b],{}).frame(0)[1],[])

if __name__=='__main__':unittest.main()
