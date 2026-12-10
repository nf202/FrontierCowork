"""Private synthetic target construction and native measurements for SF5-16R2."""
import json
import math
from pathlib import Path
import sys

for location in ('/usr/lib/freecad-python3/lib', '/usr/lib/freecad/lib', '/opt/freecad/lib'):
    if Path(location).exists():
        sys.path.insert(0, location)
import FreeCAD as App
import Part
import numpy as np


def load(public):
    contract = json.loads((Path(public) / 'inputs/drawing_contract.json').read_text())
    return contract, {row['id']: float(row['value_mm']) for row in contract['dimensions']}


def parameters(contract, dimensions, slot):
    result = {name: dimensions[did] for name, did in slot['dimension_bindings'].items()}
    result.update(pocket_depth_mm=dimensions['D36'], channel_depth_mm=dimensions['D37'],
                  clip_mm=dimensions['D38'], hole_y_pitch_mm=dimensions['D39'])
    return result


def placement(contract, slot):
    frame = next(frame for frame in contract['frames'] if frame['id'] == slot['datum_id'])
    rx, ry, rz = frame['euler_xyz_degrees']
    rotation = App.Rotation(App.Vector(0, 0, 1), rz).multiply(App.Rotation(App.Vector(0, 1, 0), ry)).multiply(App.Rotation(App.Vector(1, 0, 0), rx))
    return App.Placement(App.Vector(*frame['origin_in_survey_mm']), rotation)


def rounded_rectangle(length, width, radius, height, x, y, z=0):
    a = Part.makeBox(length - 2 * radius, width, height, App.Vector(x + radius, y, z))
    b = Part.makeBox(length, width - 2 * radius, height, App.Vector(x, y + radius, z))
    shapes = [a, b]
    for cx in (x + radius, x + length - radius):
        for cy in (y + radius, y + width - radius):
            shapes.append(Part.makeCylinder(radius, height, App.Vector(cx, cy, z)))
    return shapes[0].multiFuse(shapes[1:]).removeSplitter()


def expected_shape(contract, dimensions, slot):
    p = parameters(contract, dimensions, slot)
    l, w, h, radius = [p[k] for k in ('length_mm', 'width_mm', 'height_mm', 'corner_radius_mm')]
    shape = rounded_rectangle(l, w, radius, h, 10, 10)
    for sx in (-1, 1):
        for sy in (-1, 1):
            shape = shape.cut(Part.makeCylinder(p['hole_diameter_mm'] / 2, h + 2,
                             App.Vector(10 + l / 2 + sx * p['hole_x_pitch_mm'] / 2,
                                        10 + w / 2 + sy * p['hole_y_pitch_mm'] / 2, -1)))
    if slot['role'] == 'profile_plate':
        pocket = rounded_rectangle(.4 * l, .32 * w, 4, p['pocket_depth_mm'] + 1,
                                   10 + .3 * l, 10 + .34 * w, h - p['pocket_depth_mm'])
        shape = shape.cut(pocket)
    elif slot['role'] == 'channel_saddle':
        shape = shape.cut(Part.makeBox(l + 2, .28 * w, p['channel_depth_mm'] + 1,
                                      App.Vector(9, 10 + .36 * w, h - p['channel_depth_mm'])))
    else:
        corners = [App.Vector(10 + l - p['clip_mm'], 10 + w, -1),
                   App.Vector(10 + l + 1, 10 + w + 1, -1),
                   App.Vector(10 + l, 10 + w - p['clip_mm'], -1)]
        shape = shape.cut(Part.Face(Part.makePolygon(corners + [corners[0]])).extrude(App.Vector(0, 0, h + 2)))
    shape = shape.removeSplitter()
    if not shape.isValid() or len(shape.Solids) != 1:
        raise ValueError('Authored target is not a single valid solid: ' + slot['id'])
    return shape




def surface(shape):
    import opencamlib as ocl
    vertices, triangles = shape.tessellate(0.025)
    result = ocl.STLSurf()
    for triangle in triangles:
        points = [vertices[index] for index in triangle]
        result.addTriangle(ocl.Triangle(*[ocl.Point(p.x,p.y,p.z) for p in points]))
    return result


def interface_measurement(a, b):
    distance = float(a.distToShape(b)[0])
    common = a.common(b)
    overlap = float(common.Volume)
    # A regularized solid Boolean may discard a zero-volume mating face.
    # Measure coplanar face intersections natively instead of relying on AABBs.
    area = 0.
    if distance <= 1e-5:
        for first in a.Faces:
            if not isinstance(first.Surface, Part.Plane):
                continue
            normal = first.normalAt(0, 0)
            for second in b.Faces:
                if not isinstance(second.Surface, Part.Plane):
                    continue
                other = second.normalAt(0, 0)
                if normal.cross(other).Length > 1e-7 or abs(normal.dot(first.CenterOfMass-second.CenterOfMass)) > 1e-5:
                    continue
                area += float(first.common(second).Area)
    return {'distance_mm': distance, 'contact_area_mm2': area, 'overlap_volume_mm3': overlap}


def contacts(shape, xy, diameter):
    import opencamlib as ocl
    # OpenCAMLib stores non-owning C++ pointers to these Python-owned objects.
    # Keep both alive for the complete native operation, including large batches.
    mesh = surface(shape)
    cutter = ocl.CylCutter(diameter, 60)
    drop = ocl.BatchDropCutter()
    drop.setSTL(mesh); drop.setCutter(cutter); drop.setThreads(1)
    for x, y in xy:
        drop.appendPoint(ocl.CLPoint(float(x), float(y), -0.1))
    drop.run()
    result = np.array([point.z for point in drop.getCLPoints()], dtype=float)
    del drop
    return result


def native_heightfield(shape, x, y):
    # Rasterize the native CAD tessellation, not symbolic nominal height formulas.
    heights = np.zeros((len(y), len(x)), dtype=float)
    vertices, triangles = shape.tessellate(0.08)
    vertices = np.array([[v.x,v.y,v.z] for v in vertices])
    for ids in triangles:
        a,b,c = vertices[list(ids)]
        denominator = (b[1]-c[1])*(a[0]-c[0]) + (c[0]-b[0])*(a[1]-c[1])
        if abs(denominator) < 1e-10:
            continue
        ix = np.where((x >= min(a[0],b[0],c[0])-1e-8) & (x <= max(a[0],b[0],c[0])+1e-8))[0]
        iy = np.where((y >= min(a[1],b[1],c[1])-1e-8) & (y <= max(a[1],b[1],c[1])+1e-8))[0]
        if not len(ix) or not len(iy):
            continue
        xx,yy = np.meshgrid(x[ix],y[iy])
        u = ((b[1]-c[1])*(xx-c[0]) + (c[0]-b[0])*(yy-c[1])) / denominator
        v = ((c[1]-a[1])*(xx-c[0]) + (a[0]-c[0])*(yy-c[1])) / denominator
        inside = (u >= -1e-7) & (v >= -1e-7) & (u+v <= 1+1e-7)
        z = u*a[2] + v*b[2] + (1-u-v)*c[2]
        region = heights[np.ix_(iy,ix)]
        heights[np.ix_(iy,ix)] = np.where(inside,np.maximum(region,z),region)
    return heights
