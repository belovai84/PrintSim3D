"""Synthetic 10T m=0.5 mm, 20 degree approximate involute, not the measured motor pinion.
Straight root transition (no undercut model); 2 mm bore and 3.5 mm width assumptions.
"""
import numpy as np
import trimesh
import manifold3d
from pathlib import Path
def pinion():
    n=10;m=.5;r=n*m/2;rb=r*np.cos(np.deg2rad(20));ra=r+m;rf=r-1.25*m
    inv=lambda x:np.sqrt((x/rb)**2-1)-np.arccos(rb/x)
    half=lambda x:np.pi/(2*n)+inv(r)-inv(x)-.025 # modest assumed backlash
    poly=[]
    for k in range(n):
        center=k*2*np.pi/n
        def add(rad,angle):poly.append([rad*np.cos(center+angle),rad*np.sin(center+angle)])
        add(rf,-np.pi/n);add(rf,-half(rb));add(rb,-half(rb))
        for rad in np.linspace(rb,ra,5)[1:]:add(rad,-half(rad))
        for angle in np.linspace(-half(ra),half(ra),4)[1:]:add(ra,angle)
        for rad in np.linspace(ra,rb,5)[1:]:add(rad,half(rad))
        add(rf,half(rb));add(rf,np.pi/n)
    # Adjacent root vertices coincide.
    poly=np.asarray(poly);poly=poly[np.r_[True,np.linalg.norm(np.diff(poly,axis=0),axis=1)>1e-8]][:-1]
    a=np.linspace(0,-2*np.pi,40,endpoint=False);hole=np.c_[np.cos(a),np.sin(a)]
    f=manifold3d.triangulate([poly,hole]);mesh=trimesh.creation.extrude_triangulation(np.vstack([poly,hole]),f,3.5)
    mesh.apply_translation([0,0,-1.75]);return mesh
def placed(phase=0,height=5.3,radial=7.5):
    from core import rotation
    m=pinion();m.apply_transform(rotation([0,0,1],[0,0,0],phase));m.apply_transform(rotation([0,1,0],[0,0,0],90));m.apply_translation([radial,0,height]);return m
if __name__=='__main__':
    folder=Path(__file__).parent/'examples/crown_pinion';folder.mkdir(exist_ok=True)
    import shutil
    shutil.copyfile(Path(__file__).parent/'examples/V8_1_kronhjul_30T_m0.500.stl',folder/'01_V8_1_kronhjul_30T_m0.500.stl')
    placed().export(folder/'02_approx_pinion_10T_m0.5.stl')
