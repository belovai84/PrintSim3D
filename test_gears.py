import unittest
from pathlib import Path
import trimesh
from core import load
from gears import identify,external_ratio

HERE=Path(__file__).parent

class GearTests(unittest.TestCase):
    def test_user_v4_teeth(self):
        g=identify(load(HERE/'examples/gears/01_V4_32T.stl'));self.assertIsNotNone(g);self.assertEqual(g.teeth,32);self.assertAlmostEqual(g.module_estimate,.5,places=3)
    def test_demo_ratio(self):
        a=identify(load(HERE/'examples/gears/01_V4_32T.stl'));b=identify(load(HERE/'examples/gears/02_testprofil_16T_EJ_UTSKRIFT.stl'));self.assertEqual(b.teeth,16);self.assertEqual(external_ratio(a,b),-2);self.assertEqual(external_ratio(b,a),-.5)
    def test_crown_rejected(self):
        for p in (HERE/'examples').glob('*.stl'):self.assertIsNone(identify(load(p)),p.name)
    def test_round_and_box_rejected(self):
        self.assertIsNone(identify(trimesh.creation.annulus(r_min=3.2,r_max=8,height=4,sections=64)));self.assertIsNone(identify(trimesh.creation.box(extents=[6,6,6])))
    def test_actual_ratchet_not_spur(self):
        self.assertIsNone(identify(load(HERE/'examples/assembly/02_hjul.stl')))

if __name__=='__main__':unittest.main()
