import unittest
from pathlib import Path
import numpy as np
from core import load
from physics import Hinge,simulate,prepare_geometry,initial_hits,proxy_hits
from mechanics import ratchet_poses
from compound import approximate
from playback import Playback
from i18n import set_language
import trimesh
HERE=Path(__file__).parent

class PlaybackTests(unittest.TestCase):
    def test_seek_pause_replay(self):
        p=Playback([0,.02,.05,.12])
        self.assertEqual(p.play(10,.1),0)
        self.assertEqual(p.tick(10.3),1)
        p.pause();self.assertEqual(p.tick(100),1)
        p.seek(2);p.play(11,.5);self.assertEqual(p.tick(11.2),3)
        self.assertIsNone(p.started)
        self.assertEqual(p.play(20,1),0)
    def test_invalid_times(self):
        with self.assertRaises(ValueError):Playback([0,0])
        with self.assertRaises(ValueError):Playback([0,float('nan')])
    def test_speed(self):
        p=Playback([0,.1,.2])
        p.play(0,.5);self.assertEqual(p.tick(.21),1)
        p.pause();p.play(1,2);self.assertEqual(p.tick(1.06),2)

class CompoundTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        set_language('en')
        cls.ms=[load(p) for p in sorted((HERE/'examples/crown_contact').glob('*.stl'))]
    @classmethod
    def tearDownClass(cls):set_language('sv')
    def calculate(self,torque=.005,dt=.00005):
        return simulate(self.ms,[Hinge(0,(0,0,1),(0,0,1.425),torque)],advanced=True,allow_concave=True,duration=.06,dt=dt,friction=.4)
    def test_real_crown_contact(self):
        a,b=self.calculate(),self.calculate(-.005)
        self.assertGreater(a['contact_steps'],0);self.assertGreater(b['contact_steps'],0)
        self.assertGreater(a['rows'][-1,1],1);self.assertLess(b['rows'][-1,1],-1)
        self.assertLess(a['peak_penetration'],.06)
        self.assertGreater(a['piece_counts'][0],1)
        self.assertLess(a['excess_mm3'][0]/self.ms[0].volume,.0201)
    def test_crown_half_step(self):
        a,b=self.calculate(),self.calculate(dt=.000025)
        self.assertLess(abs(a['rows'][-1,1]-b['rows'][-1,1]),.1)
    def test_all_ratchet_parts_and_rejection(self):
        ms=[load(HERE/'examples/assembly'/n).apply_transform(m) for n,m in ratchet_poses().items()]
        gs=prepare_geometry(ms,True,True)
        self.assertEqual(len(gs),4)
        self.assertTrue(all(g.excess_fraction<=.0201 for g in gs))
        hits=initial_hits(ms);self.assertTrue(hits)
        with self.assertRaisesRegex(ValueError,'Initial STL geometry overlaps'):
            simulate(ms,[Hinge(0,(0,0,1),(0,0,0),.005)],advanced=True,allow_concave=True,duration=.02)
    def test_invalid_and_budget(self):
        m=self.ms[0].copy();m.update_faces(np.arange(len(m.faces)-1))
        with self.assertRaises(ValueError):approximate(m)
        with self.assertRaises(ValueError):approximate(self.ms[0],max_pieces=1)
    def test_partition_covers_original(self):
        from solid import solid
        from manifold3d import Manifold,OpType
        g=prepare_geometry(self.ms,True,True)[0]
        u=Manifold.batch_boolean([solid(p) for p in g.pieces],OpType.Add)
        original=solid(self.ms[0])
        self.assertLess((original-u).volume(),.001)
        self.assertAlmostEqual((u-original).volume(),g.excess_mm3,delta=.002)
    def test_proxy_overlap_rejected(self):
        # A controlled approximate convex proxy extends into a gap.
        from compound import Compound
        a=trimesh.creation.box(extents=[2,2,2]);b=trimesh.creation.box(extents=[1,1,1]);b.apply_translation([1.3,0,0])
        self.assertTrue(proxy_hits([Compound([a],.1,.01,.1),Compound([b],0,0,0)]))
if __name__=='__main__':unittest.main()
