"""Generate deliberately coarse, non-involute demonstration gears, not print designs."""
from pathlib import Path
import numpy as np
import manifold3d
import trimesh

def gear(n, center, phase=0):
    # pitch radius n/2; trapezoid teeth with a generous gap
    angles=(np.arange(n)[:,None]+np.array([-.5,-.28,-.16,.16,.28]))*2*np.pi/n+phase
    radii=n/2+np.array([-.55,-.55,.45,.45,-.55])
    xy=np.stack((radii*np.cos(angles),radii*np.sin(angles)),axis=-1).reshape(-1,2)
    xy+=center
    f=manifold3d.triangulate([xy])
    m=trimesh.creation.extrude_triangulation(xy,f,3)
    return m
if __name__=='__main__':
    folder=Path(__file__).parent/'examples/contact_gears';folder.mkdir(exist_ok=True)
    for i,m in enumerate([gear(12,[0,0]),gear(18,[15.15,0],np.pi/18)]):
        m.export(folder/f'{i+1:02d}_contact_gear_{[12,18][i]}T.stl')
