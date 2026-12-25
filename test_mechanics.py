import unittest
import numpy as np
import trimesh
from mechanics import pairs, coaxial_candidate, ratchet_poses, motion
class Tests(unittest.TestCase):
    def test_pairs(self):
        a=trimesh.creation.box(); b=a.copy(); c=a.copy().apply_translation([10,0,0]); self.assertEqual(len(pairs([a,b,c],lambda a,b:(1,None))),1)
    def test_center(self):
        a=trimesh.creation.box(); b=a.copy().apply_translation([2,3,4]); t=coaxial_candidate(a,b); np.testing.assert_allclose(t[:3,3],[2,3,0])
    def test_motion(self):
        a=trimesh.creation.box().apply_translation([2,0,0]); b=motion([a],{0:([0,0,1],[0,0,0],1)},90)[0]; np.testing.assert_allclose(b.centroid,[0,2,0],atol=1e-8)
    def test_preset(self):
        from pathlib import Path
        for name,t in ratchet_poses().items():
            self.assertTrue((Path(__file__).parent/'examples'/'assembly'/name).exists()); self.assertEqual(t.shape,(4,4))
if __name__=='__main__':unittest.main()
