from i18n import t
import numpy as np
import trimesh

def load(path):
    m = trimesh.load(path, force='mesh')
    if m.is_empty:
        raise ValueError(t('Empty mesh'))
    return m

def inspect(m):
    return {'size_mm': m.extents.round(3).tolist(), 'watertight': bool(m.is_watertight), 'winding_consistent': bool(m.is_winding_consistent), 'faces': len(m.faces)}

def overlap(a, b):
    d = np.minimum(a.bounds[1], b.bounds[1]) - np.maximum(a.bounds[0], b.bounds[0])
    return bool(np.all(d >= 0))

def surface_contacts(a, b):
    import vtk

    def poly(m):
        from vtk.util.numpy_support import numpy_to_vtk, numpy_to_vtkIdTypeArray
        p = vtk.vtkPolyData()
        pts = vtk.vtkPoints()
        pts.SetData(numpy_to_vtk(np.asarray(m.vertices), deep=True))
        p.SetPoints(pts)
        cells = vtk.vtkCellArray()
        f = np.column_stack((np.full(len(m.faces), 3), m.faces)).astype(np.int64)
        cells.SetCells(len(f), numpy_to_vtkIdTypeArray(f.ravel(), deep=True))
        p.SetPolys(cells)
        return p
    if not overlap(a, b):
        return 0
    c = vtk.vtkCollisionDetectionFilter()
    c.SetInputData(0, poly(a))
    c.SetInputData(1, poly(b))
    c.SetMatrix(0, vtk.vtkMatrix4x4())
    c.SetMatrix(1, vtk.vtkMatrix4x4())
    c.SetCollisionModeToAllContacts()
    c.SetBoxTolerance(0)
    c.SetCellTolerance(0)
    c.Update()
    return c.GetNumberOfContacts()

def rotation(axis, pivot, degrees):
    if np.linalg.norm(axis) == 0:
        raise ValueError(t('Axis must be nonzero'))
    return trimesh.transformations.rotation_matrix(np.radians(degrees), axis, point=pivot)

def sweep(a, b, axis, pivot, steps=36, ratio=0, axis_b=(0, 0, 1), pivot_b=(0, 0, 0)):
    if not 1 <= steps <= 720:
        raise ValueError(t('Steps must be 1–720'))
    return [(float(d), surface_contacts(a.copy().apply_transform(rotation(axis, pivot, d)), b.copy().apply_transform(rotation(axis_b, pivot_b, d * ratio)))) for d in np.linspace(0, 360, steps, endpoint=False)]

def insertion(a, b, axis=(0, 0, 1), step=0.25):
    """Sample a straight insertion in both directions, preserving lateral alignment."""
    axis = np.asarray(axis, dtype=float)
    norm = np.linalg.norm(axis)
    if not norm or not np.isfinite(norm) or (not 0.05 <= step <= 2):
        raise ValueError(t('Invalid axis or step (0.05–2 mm)'))
    axis /= norm
    ap = a.vertices @ axis
    bp = b.vertices @ axis
    lo = float(bp.min() - ap.max() - step)
    hi = float(bp.max() - ap.min() + step)
    n = int(np.ceil((hi - lo) / step)) + 1
    if n > 2000:
        raise ValueError(t('Too many samples; increase step'))
    return [(float(d), surface_contacts(a.copy().apply_translation(axis * d), b)) for d in np.linspace(lo, hi, n)]
