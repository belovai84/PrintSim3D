import unittest
from pathlib import Path
import numpy as np
import trimesh
from core import load
from planner import plan_assembly,animation_frames
from simulation import RotationRun
from assembly import AssemblyCheck

HERE=Path(__file__).parent
class PlannerTests(unittest.TestCase):
    def setUp(self):self.ms=[load(x) for x in sorted((HERE/'examples/multi').glob('*.stl'))]
    def test_four_part_plan(self):
        p=plan_assembly(self.ms,0);self.assertTrue(p.complete);self.assertEqual(set(p.installed),set(range(4)));self.assertEqual(len(p.steps),3)
        seen={0}
        for s in p.steps:self.assertIn(s.target,seen);self.assertNotIn(s.moving,seen);self.assertGreaterEqual(s.clearance,.2);self.assertGreater(s.samples,1);seen.add(s.moving)
        self.assertEqual(RotationRun(p.final(self.ms),{}).frame(0)[1],[])
    def test_exact_display_frames(self):
        p=plan_assembly(self.ms,0);frames=list(animation_frames(p,self.ms,max_display=12));self.assertTrue(frames);self.assertEqual(frames[0][3][0],0);self.assertEqual(len(frames[-1][3]),4)
        for k,i,n,ids,ms in frames:
            self.assertEqual(len(ids),len(set(ids)));self.assertEqual(RotationRun(ms,{}).frame(0)[1],[],(k,i))
        final=p.final(self.ms);last=frames[-1]
        for j,m in zip(last[3],last[4]):np.testing.assert_allclose(m.vertices,final[j].vertices,atol=1e-8)
    def test_incomplete_plan(self):
        p=plan_assembly(self.ms[:2]+[trimesh.creation.box(extents=[3,3,3])],0);self.assertFalse(p.complete);self.assertIn(2,p.unplaced);self.assertEqual(len(p.installed),2)
    def test_cancel(self):self.assertTrue(plan_assembly(self.ms,0,progress=lambda k,n:False).cancelled)
    def test_budget(self):
        p=plan_assembly(self.ms,0,max_attempts=1);self.assertFalse(p.complete);self.assertTrue(p.limited);self.assertEqual(p.attempts,1)
    def test_actual_ratchet_not_certified(self):
        paths=[HERE/'examples/assembly'/x for x in ['03_testbas.stl','01_drivaxel.stl','02_hjul.stl','04_sparr.stl']];ms=[load(p) for p in paths];p=plan_assembly(ms,0,max_attempts=12);self.assertFalse(p.complete);self.assertIn(3,p.unplaced)
    def test_path_start(self):
        _,_,ps,_=AssemblyCheck(self.ms[:2],1,0).search();p=next(p for p in ps if p.insertable);self.assertTrue(all(len(x)==5 for x in p.paths));self.assertTrue(any(x[1]=='free' and abs(x[4])>0 for x in p.paths))
if __name__=='__main__':unittest.main()
