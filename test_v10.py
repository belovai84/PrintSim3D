import unittest, math,json,string
from pathlib import Path
import numpy as np
import trimesh
from core import load
from physics import Hinge,simulate,convex_issues
from strength import beam
from simulation import RotationRun
from mechanics import ratchet_poses
from i18n import t,set_language
HERE=Path(__file__).parent

class PhysicsTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.ms=[load(p) for p in sorted((HERE/'examples/physics').glob('*.stl'))]
        cls.h=Hinge(0,(0,0,1),(0,0,0),.005)
    def run_model(self,mu,dt=.00005):
        return simulate(self.ms,[self.h],friction=mu,duration=.12,dt=dt)
    def test_contact_and_friction(self):
        r=self.run_model(.4);self.assertGreater(r['contact_steps'],0);self.assertGreater(r['peak_normal'],0);self.assertGreater(r['peak_tangent'],0);self.assertGreater(r['peak_reaction'][0],0);self.assertLess(r['peak_penetration'],.1);self.assertTrue(60<r['rows'][-1,1]<70)
    def test_frictionless(self):
        r=self.run_model(0);self.assertGreater(r['peak_normal'],0);self.assertAlmostEqual(r['peak_tangent'],0,places=10)
    def test_half_step(self):
        a,b=self.run_model(.4),self.run_model(.4,.000025);self.assertLess(abs(a['rows'][-1,1]-b['rows'][-1,1]),2);self.assertLess(abs(a['peak_normal']-b['peak_normal']),.02)
    def test_torque_free_motion(self):
        ms=[self.ms[0],self.ms[1].copy().apply_translation([0,100,0])]
        r=simulate(ms,[self.h],duration=.02,dt=.00005);q=r['rows'][-1,1];self.assertGreater(q,0);self.assertEqual(r['contact_steps'],0)
        # Compare to analytic damped rotation (damping 1e-8 Nms/rad).
        m=ms[0].copy().apply_scale(.001);I=m.moment_inertia[2,2]*1240;b=1e-8;T=.005*.001;sec=.02
        expected=math.degrees(T/b*(sec-I/b*(1-math.exp(-b*sec/I))))
        self.assertAlmostEqual(q/expected,1,delta=.015)
    def test_reverse(self):
        r=simulate([self.ms[0],self.ms[1].copy().apply_translation([0,100,0])],[Hinge(0,(0,0,1),(0,0,0),-.005)],duration=.02,dt=.00005);self.assertLess(r['rows'][-1,1],0)
    def test_bearing_friction(self):
        r=simulate(self.ms,[Hinge(0,(0,0,1),(0,0,0),.005,.02)],duration=.02,dt=.00005);self.assertLess(abs(r['rows'][-1,1]),.5)
    def test_passive_follower_is_contact_driven(self):
        r=simulate(self.ms,[self.h,Hinge(1,(0,0,1),(0,14,0))],friction=.4,duration=.12,dt=.00005)
        self.assertGreater(r['contact_steps'],0);self.assertGreater(abs(r['rows'][-1,2]),5)
    def test_initial_collision_rejected(self):
        ms=[self.ms[0],self.ms[0].copy()]
        with self.assertRaises(ValueError):simulate(ms,[self.h],duration=.02)
    def test_actual_ratchet_and_crown_rejected(self):
        folder=HERE/'examples/assembly'
        ms=[load(folder/name).apply_transform(m) for name,m in ratchet_poses().items()]
        self.assertGreaterEqual(len(convex_issues(ms)),3);self.assertTrue(RotationRun(ms,{}).frame(0)[1])
        with self.assertRaises(ValueError):simulate(ms,[self.h],duration=.02)
        c=load(HERE/'examples/V8_1_kronhjul_30T_m0.500.stl')
        self.assertTrue(convex_issues([c]));self.assertTrue(c.is_volume)
        with self.assertRaises(ValueError):simulate([c,self.ms[1]],[self.h],duration=.02)

class StrengthTests(unittest.TestCase):
    def test_rect_fem(self):
        L,b,h,E,F=30,4,4,2500,1.;I=b*h**3/12
        r=beam(L,b,h,E,25,F);self.assertAlmostEqual(r['tip'],F*L**3/(3*E*I),places=9);self.assertAlmostEqual(r['bending'],F*L*(h/2)/I);self.assertAlmostEqual(r['reaction'],-F,places=8);self.assertAlmostEqual(r['moment'],-F*L,places=8)
    def test_round_torsion(self):
        r=beam(30,4,4,2500,25,0,axial=5,torque=2,shape='round')
        J=math.pi*4**4/32;self.assertAlmostEqual(r['torsion_shear'],2*2/J);self.assertAlmostEqual(r['twist_deg'],math.degrees(2*30/(2500/2.7*J)));self.assertGreater(r['axial_extension'],0)
    def test_mesh_convergence(self):
        a,b=beam(30,4,4,2500,25,1,elements=1),beam(30,4,4,2500,25,1,elements=24);self.assertAlmostEqual(a['tip'],b['tip'],places=8)
    def test_invalid_and_large(self):
        with self.assertRaises(ValueError):beam(3,4,4,2500,25,1)
        with self.assertRaises(ValueError):beam(30,4,4,2500,25,1,torque=1)
        self.assertFalse(beam(30,4,4,2500,25,100)['small_deflection'])

class LanguageTests(unittest.TestCase):
    def tearDown(self):set_language('sv')
    def test_catalog_formats(self):
        D=json.loads((HERE/'translations.json').read_text())
        for k,r in D.items():
            for lang in ('sv','en'):
                self.assertEqual([x for _,x,_,_ in string.Formatter().parse(k) if x is not None],[x for _,x,_,_ in string.Formatter().parse(r[lang]) if x is not None],k)
    def test_switch(self):
        set_language('en');self.assertEqual(t('Simulera rotation'),'Simulate rotation');self.assertIn('Sample 2/181',t('Motorvinkel {0:.2f}° | Mätpunkt {1}/{2} | {3} delpar',2,2,181,3))
        set_language('sv');self.assertEqual(t('Simulera rotation'),'Simulera rotation');self.assertEqual(t('Invalid beam parameters.'),'Ogiltiga balkparametrar.')

if __name__=='__main__':unittest.main()
