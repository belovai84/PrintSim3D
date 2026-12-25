import unittest
from pathlib import Path
import numpy as np
import trimesh
from core import load
from mechanics import ratchet_poses
from multi_repair import search_multi,verify_multi,comparison,diagnosis,MultiProposal,hits_of
from i18n import set_language
HERE=Path(__file__).parent

def box(center,extents):
    return trimesh.creation.box(extents=extents).apply_translation(center)

class MultiRepairTests(unittest.TestCase):
    def setUp(self):
        self.ms=[box([0,0,0],[4,4,4]),box([2.5,0,0],[2,2,2]),box([-2.5,0,0],[2,2,2])]
    def test_multiple_moves_fixed_and_originals(self):
        originals=[m.vertices.copy() for m in self.ms]
        p=search_multi(self.ms,[0])
        self.assertEqual(len(p.before),2);self.assertEqual(len(p.steps),2);self.assertFalse(p.after)
        result,hits=verify_multi(self.ms,p);self.assertFalse(hits)
        np.testing.assert_array_equal(result[0].vertices,originals[0])
        for a,b in zip(self.ms,originals):np.testing.assert_array_equal(a.vertices,b)
        self.assertEqual({s.part for s in p.steps},{1,2})
    def test_all_fixed_no_changes(self):
        p=search_multi(self.ms,[0,1,2]);self.assertFalse(p.steps);self.assertEqual(len(p.after),2)
        self.assertIn('mm³',diagnosis(p.after,['A','B','C']))
    def test_no_fixed_rejected(self):
        with self.assertRaises(ValueError):search_multi(self.ms,[])
    def test_fixed_tampering_rejected(self):
        p=search_multi(self.ms,[0])
        bad=MultiProposal((0,p.steps[0].part),p.steps,p.before,p.after)
        with self.assertRaises(ValueError):verify_multi(self.ms,bad)
    def test_no_overlap_no_move(self):
        ms=[self.ms[0],box([10,0,0],[1,1,1])]
        p=search_multi(ms,[0]);self.assertFalse(p.steps);self.assertFalse(p.after)
    def test_cylinder_diagnosis_is_conditional(self):
        sh=trimesh.creation.cylinder(radius=3,height=5,sections=64)
        ho=trimesh.creation.annulus(r_min=2.9,r_max=6,height=4,sections=64)
        ms=[sh,ho];hits=hits_of(ms)
        txt=diagnosis(hits,['shaft','hole'],ms)
        self.assertIn('Möjligt axel/hål-par',txt);self.assertIn('Ø6.000',txt);self.assertIn('Ø5.800',txt)
    def test_actual_ratchet_with_fixed_base(self):
        ms=[load(HERE/'examples/assembly'/n).apply_transform(m) for n,m in ratchet_poses().items()]
        p=search_multi(ms,[1,0]) # lock shaft & base
        self.assertEqual(len(p.before),2);self.assertTrue(p.steps)
        result,hits=verify_multi(ms,p);self.assertEqual(len(hits),1)
        self.assertAlmostEqual(hits[0][2],4.7562,places=4)
        self.assertIn('4.756200',diagnosis(hits,['shaft','base','wheel','pawl'],result))
    def test_english(self):
        try:
            set_language('en')
            self.assertIn('Before:',comparison([],[]))
            self.assertIn('No volume overlap',diagnosis([],[]))
        finally:set_language('sv')
if __name__=='__main__':unittest.main()
