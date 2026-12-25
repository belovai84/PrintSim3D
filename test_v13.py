import unittest
from pathlib import Path
import numpy as np
import trimesh
from core import load
from mechanics import ratchet_poses
from repair import search_pose,verified_pose
from physics import Hinge,simulate,initial_hits
from verdict import verdict
from i18n import set_language

HERE=Path(__file__).parent

class PoseTests(unittest.TestCase):
    def test_box_repair_preserves_original(self):
        a=trimesh.creation.box(extents=[4,4,4]);b=trimesh.creation.box(extents=[2,2,2]);b.apply_translation([2.5,0,0])
        c=trimesh.creation.box(extents=[1,1,1]);c.apply_translation([4.5,0,0])
        ms=[a,b,c];before=b.vertices.copy()
        p=search_pose(ms,1)
        self.assertTrue(p)
        for q in p:
            fixed,hits=verified_pose(ms,q)
            self.assertFalse(any((i,j)==(1,2) for i,j,_,_ in hits))
        self.assertTrue(any(q.pairs==0 for q in p))
        np.testing.assert_array_equal(before,b.vertices)
    def test_ratchet_partial_not_pass(self):
        ms=[load(HERE/'examples/assembly'/n).apply_transform(m) for n,m in ratchet_poses().items()]
        self.assertEqual(len(initial_hits(ms)),2)
        p=search_pose(ms,2)
        self.assertTrue(p)
        _,hits=verified_pose(ms,p[0])
        self.assertEqual(len(hits),1)
        self.assertAlmostEqual(hits[0][2],4.7562,places=4)
    def test_verdict_localization(self):
        try:
            set_language('sv');self.assertEqual(verdict('fail')[0],'UNDERKÄND MONTERING')
            self.assertNotEqual(verdict('pass')[1],verdict('warning')[1])
            set_language('en');self.assertNotEqual(verdict('fail')[0],'UNDERKÄND MONTERING')
        finally:set_language('sv')

class PinionTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.ms=[load(x) for x in sorted((HERE/'examples/crown_pinion').glob('*.stl'))]
    def run_model(self,torque,dt=.00005):
        return simulate(self.ms,[Hinge(1,(1,0,0),(7.5,0,5.3),torque),Hinge(0,(0,0,1),(0,0,1.425),0)],advanced=True,allow_concave=True,duration=.06,dt=dt,friction=.4)
    def test_actual_exported_geometry(self):
        self.assertTrue(all(m.is_volume for m in self.ms))
        self.assertFalse(initial_hits(self.ms))
        d=2*np.max(np.linalg.norm(self.ms[1].vertices[:,1:]-[0,5.3],axis=1))
        self.assertAlmostEqual(d,6,places=3)
    def test_drive_reverse_convergence_and_force(self):
        a,b,c=self.run_model(.001),self.run_model(-.001),self.run_model(.001,.000025)
        for r,sign in [(a,1),(b,-1),(c,1)]:
            x,y=r['rows'][-1,1:3]
            self.assertGreater(sign*x,20);self.assertGreater(sign*y,5)
            self.assertAlmostEqual(y/x,1/3,delta=.05)
            self.assertGreater(r['contact_steps'],0)
            self.assertLess(r['peak_penetration'],.08)
            self.assertEqual(len(r['contact_frames']),len(r['rows']))
            self.assertGreater(r['peak_contact_force'],0)
            for vs in r['contact_frames']:
                for pos,force,mag in vs:
                    self.assertTrue(np.all(np.isfinite(pos)))
                    self.assertAlmostEqual(float(np.linalg.norm(force)),mag,places=10)
        np.testing.assert_allclose(a['rows'][-1,1:3],c['rows'][-1,1:3],atol=.2)
        print('PINION +, -, half dt (angles):',a['rows'][-1,1:3],b['rows'][-1,1:3],c['rows'][-1,1:3])
        print('PINION penetration and steps:',a['peak_penetration'],a['contact_steps'])
if __name__=='__main__':unittest.main()
