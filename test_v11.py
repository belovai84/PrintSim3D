import unittest
from pathlib import Path
import numpy as np
from core import load
from physics import Hinge,simulate,collision_geometry
from simulation import RotationRun
from decomposition import extrusion_pieces
from mechanics import ratchet_poses
from i18n import set_language
import trimesh
HERE=Path(__file__).parent
class ContactTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        set_language('en')
        cls.gears=[load(p) for p in sorted((HERE/'examples/contact_gears').glob('*.stl'))]
    @classmethod
    def tearDownClass(cls):set_language('sv')
    def calculate(self,torque=.005,dt=.00005,friction=.4):
        return simulate(self.gears,[Hinge(0,(0,0,1),(0,0,1.5),torque),Hinge(1,(0,0,1),(15.15,0,1.5))],allow_concave=True,duration=.12,dt=dt,friction=friction)
    def test_profile_partition_volume(self):
        for m in self.gears:
            p=extrusion_pieces(m)
            self.assertGreater(len(p),1)
            self.assertTrue(all(x.is_volume and x.is_convex for x in p))
            self.assertAlmostEqual(sum(x.volume for x in p)/m.volume,1,delta=2e-6)
    def test_hole_preserved(self):
        m=trimesh.creation.annulus(r_min=3,r_max=5,height=3,sections=24)
        p=extrusion_pieces(m)
        shaft=trimesh.creation.cylinder(radius=2,height=3,sections=24)
        self.assertFalse(RotationRun([shaft,*p],{}).frame(0)[1])
    def test_gear_contact_bidirectional(self):
        for torque in [.005,-.005]:
            r=self.calculate(torque)
            a,b=r['rows'][-1,1:3]
            self.assertGreater(a*torque,0)
            self.assertLess(b*torque,0)
            self.assertGreater(abs(b),40)
            self.assertGreater(r['contact_steps'],0)
            self.assertLess(r['peak_penetration'],.08)
            self.assertAlmostEqual(b/a,-2/3,delta=.06)
    def test_half_step(self):
        a,b=self.calculate(),self.calculate(dt=.000025)
        self.assertLess(np.max(np.abs(a['rows'][-1,1:3]-b['rows'][-1,1:3])),1)
    def test_frictionless_contact(self):
        r=self.calculate(friction=0)
        self.assertEqual(r['peak_tangent'],0)
        self.assertGreater(r['contact_steps'],0)
        self.assertLess(r['rows'][-1,2],-10)
    def test_fine_gears_rejected(self):
        m=load(next((HERE/'examples/train').glob('01*')))
        with self.assertRaises(ValueError):collision_geometry(m,True)
    def test_original_crown_rejected(self):
        m=load(HERE/'examples/V8_1_kronhjul_30T_m0.500.stl')
        with self.assertRaises(ValueError):collision_geometry(m,True)
    def test_original_ratchet_not_certified(self):
        ms=[load(HERE/'examples/assembly'/name).apply_transform(m) for name,m in ratchet_poses().items()]
        self.assertTrue(RotationRun(ms,{}).frame(0)[1])
        with self.assertRaises(ValueError):simulate(ms,[Hinge(0,(0,0,1),(0,0,0),.005)],allow_concave=True,duration=.02)
if __name__=='__main__':unittest.main()
