import unittest
from pathlib import Path
import numpy as np
import trimesh
from core import load
from features import detect
from assembly import AssemblyCheck, matches

HERE=Path(__file__).parent

def shaft(r=3,height=12):return trimesh.creation.cylinder(radius=r,height=height,sections=64)
def ring(r=3.2):return trimesh.creation.annulus(r_min=r,r_max=8,height=4,sections=64)

class AssemblyTests(unittest.TestCase):
    def test_round_geometry(self):
        a=detect(shaft());b=detect(ring());self.assertEqual(len(a),1);self.assertEqual(a[0].kind,'shaft');self.assertAlmostEqual(a[0].diameter,6)
        hole=next(c for c in b if c.kind=='hole');self.assertAlmostEqual(hole.diameter,6.4);self.assertAlmostEqual(hole.length,4);self.assertLess(hole.minimum_radius,hole.radius)
    def test_angled_geometry(self):
        t=trimesh.transformations.euler_matrix(.4,.8,.2);t[:3,3]=[16,-8,3];c=detect(shaft().apply_transform(t))[0]
        np.testing.assert_allclose(c.center,t[:3,3],atol=1e-7);self.assertAlmostEqual(abs(c.axis@t[:3,2]),1,places=7)
    def test_slightly_tilted_axis(self):
        t=trimesh.transformations.euler_matrix(0,np.deg2rad(.4),0);c=detect(shaft(height=30).apply_transform(t))[0];self.assertAlmostEqual(abs(c.axis@t[:3,2]),1,places=7)
    def test_box_not_round(self):self.assertEqual(detect(trimesh.creation.box(extents=[5,5,20])),[])
    def test_transformed_example_fit(self):
        ms=[load(HERE/'examples/fit'/p) for p in ['01_axel.stl','02_hallare.stl']];a,b,ps,cancel=AssemblyCheck(ms,0,1).search();self.assertFalse(cancel);self.assertEqual(len(ps),1);p=ps[0];self.assertTrue(p.insertable);self.assertAlmostEqual(p.match.nominal,.4,places=5);self.assertGreater(p.match.conservative,.39);self.assertEqual(p.overlap,0)
        mounted=ms[0].copy().apply_transform(p.transform);c=detect(mounted)[0];self.assertAlmostEqual(abs(c.axis[2]),1,places=6);np.testing.assert_allclose(c.center[:2],[0,0],atol=1e-5)
    def test_smaller_hole(self):
        _,_,ps,_=AssemblyCheck([shaft(),ring(2.9)],0,1).search();self.assertEqual(len(ps),1);self.assertFalse(ps[0].insertable);self.assertLess(ps[0].match.conservative,0);self.assertGreater(ps[0].overlap,0)
    def test_other_parts_block_both_paths(self):
        top=trimesh.creation.box(extents=[10,10,1]).apply_translation([0,0,8]);bottom=top.copy().apply_translation([0,0,-16]);
        _,_,ps,_=AssemblyCheck([shaft(height=6),ring(),top,bottom],0,1).search();p=ps[0];self.assertEqual(p.overlap,0);self.assertFalse(p.insertable);self.assertEqual({q[1] for q in p.paths},{'blocked'})
    def test_actual_ratchet_base(self):
        ms=[load(HERE/'examples/assembly'/p) for p in ['01_drivaxel.stl','03_testbas.stl']];a,b,ps,_=AssemblyCheck(ms,0,1).search();self.assertEqual(len(ps),2)
        long=next(p for p in ps if p.match.moving.length>7);short=next(p for p in ps if p.match.moving.length<3)
        self.assertAlmostEqual(long.match.nominal,.4,places=4);self.assertEqual(long.overlap,0);self.assertFalse(long.insertable);self.assertEqual({p[1] for p in long.paths},{'blocked'});self.assertTrue(short.insertable)
    def test_reverse_moving_hole(self):
        a=shaft();b=ring().apply_translation([20,0,0]);_,_,ps,_=AssemblyCheck([a,b],1,0).search();self.assertTrue(ps[0].insertable);self.assertEqual(ps[0].match.moving.kind,'hole')
    def test_cancel(self):
        _,_,ps,cancel=AssemblyCheck([shaft(),ring()],0,1).search(progress=lambda k,n:False);self.assertTrue(cancel);self.assertEqual(ps,[])
    def test_invalid_solid(self):
        a=shaft();a.update_faces(np.arange(len(a.faces)-1));
        with self.assertRaises(ValueError):AssemblyCheck([a,ring()],0,1)

if __name__=='__main__':unittest.main()
