import unittest
from pathlib import Path
import numpy as np
from core import load
from simulation import Joint,RotationRun,sample_angles
from gear_network import candidates,propagate,Edge,direction_arrow

HERE=Path(__file__).parent
class TrainTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.ms=[load(p) for p in sorted((HERE/'examples/train').glob('*.stl'))];cls.gs,cls.edges=candidates(cls.ms)
    def test_recognition(self):self.assertEqual([g.teeth for g in self.gs],[24,36,24]);self.assertEqual([(e.a,e.b) for e in self.edges],[(0,1),(1,2)])
    def test_ratios(self):
        r,c=propagate(3,self.edges,0);self.assertEqual(c,[]);self.assertAlmostEqual(r[1],-2/3);self.assertAlmostEqual(r[2],1)
    def test_collision_free_full_turn(self):
        ratios,_=propagate(3,self.edges,0);j={i:Joint(tuple(self.gs[i].axis),tuple(self.gs[i].center),r) for i,r in ratios.items()};run=RotationRun(self.ms,j)
        for a in sample_angles(j,max_step=2):self.assertEqual(run.frame(float(a))[1],[],a)
    def test_reverse_full_turn(self):
        ratios,_=propagate(3,self.edges,0);j={i:Joint(tuple(self.gs[i].axis),tuple(self.gs[i].center),r) for i,r in ratios.items()};run=RotationRun(self.ms,j)
        for a in sample_angles(j,max_step=2,direction=-1):self.assertEqual(run.frame(float(a))[1],[],a)
    def test_conflict(self):
        edges=[Edge(0,1,-1,0,0,0),Edge(1,2,-1,0,0,0),Edge(0,2,-1,0,0,0)];self.assertTrue(propagate(3,edges,0)[1])
    def test_far_or_wrong_axis_not_connected(self):
        ms=[self.ms[0],self.ms[1].copy().apply_translation([50,0,0])];self.assertFalse(candidates(ms)[1]);ms=[self.ms[0],self.ms[1].copy().apply_translation([0,0,12])];self.assertFalse(candidates(ms)[1])
    def test_direction_arrow(self):
        j=Joint((0,0,1),(0,0,0),1);p,t,r=direction_arrow(j,self.ms[0],1);q,u,s=direction_arrow(j,self.ms[0],-1);self.assertGreater(np.cross(p[1]-p[0],p[2]-p[1])[2],0);self.assertLess(np.cross(q[1]-q[0],q[2]-q[1])[2],0)
if __name__=='__main__':unittest.main()
