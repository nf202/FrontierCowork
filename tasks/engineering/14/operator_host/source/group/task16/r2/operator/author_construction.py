"""Unmounted private author CAD and NC generators; not a checker dependency."""
import math
from pathlib import Path
import numpy as np
from target_geometry import App, parameters, placement, contacts
from machining import fixture_clearance, swept_envelope_clearance


def editable_document(contract, dimensions, slot, path):
    doc = App.newDocument('Author_' + slot['id'])
    counter = [0]
    def name(prefix):
        counter[0] += 1
        return f'{prefix}{counter[0]}'
    def box(l, w, h, x, y, z=0):
        obj = doc.addObject('Part::Box', name('Box'))
        obj.Length, obj.Width, obj.Height = l, w, h
        obj.Placement.Base = App.Vector(x, y, z)
        return obj
    def cylinder(r, h, x, y, z=0):
        obj = doc.addObject('Part::Cylinder', name('Cylinder'))
        obj.Radius, obj.Height = r, h
        obj.Placement.Base = App.Vector(x, y, z)
        return obj
    def cut(a, b, final=False):
        obj = doc.addObject('Part::Cut', 'FinishedPart' if final else name('Cut'))
        obj.Base, obj.Tool = a, b
        return obj
    def rounded(l, w, r, h, x, y, z=0):
        shapes = [box(l - 2*r, w, h, x+r, y, z), box(l, w-2*r, h, x, y+r, z)]
        for cx in (x+r, x+l-r):
            for cy in (y+r, y+w-r):
                shapes.append(cylinder(r, h, cx, cy, z))
        obj = doc.addObject('Part::MultiFuse', name('RoundedProfile'))
        obj.Shapes = shapes
        return obj
    p = parameters(contract, dimensions, slot)
    l, w, h, r = [p[k] for k in ('length_mm', 'width_mm', 'height_mm', 'corner_radius_mm')]
    body = rounded(l, w, r, h, 10, 10)
    for sx in (-1, 1):
        for sy in (-1, 1):
            body = cut(body, cylinder(p['hole_diameter_mm']/2, h+2,
                       10+l/2+sx*p['hole_x_pitch_mm']/2, 10+w/2+sy*p['hole_y_pitch_mm']/2, -1))
    if slot['role'] == 'profile_plate':
        feature = rounded(.4*l, .32*w, 4, p['pocket_depth_mm']+1,
                          10+.3*l, 10+.34*w, h-p['pocket_depth_mm'])
    elif slot['role'] == 'channel_saddle':
        feature = box(l+2, .28*w, p['channel_depth_mm']+1, 9, 10+.36*w, h-p['channel_depth_mm'])
    else:
        # A rotated native box defines the exact diagonal half-plane.
        distance = 4*max(l,w)
        origin = App.Vector(10+l-p['clip_mm']-distance/math.sqrt(2), 10+w+distance/math.sqrt(2), -1)
        feature = box(2*distance, distance, h+2, origin.x, origin.y, origin.z)
        feature.Placement.Rotation = App.Rotation(App.Vector(0,0,1), -45)
    final = cut(body, feature, final=True)
    final.Placement = placement(contract, slot)
    final.addProperty('App::PropertyString', 'DrawingSlot').DrawingSlot = slot['id']
    final.addProperty('App::PropertyString', 'SurveyDatum').SurveyDatum = slot['datum_id']
    doc.recompute()
    path = Path(path); path.parent.mkdir(parents=True, exist_ok=True)
    doc.saveAs(str(path))
    final.Shape.exportStep(str(path.with_suffix('.step')))
    App.closeDocument(doc.Name)


def make_programs(directory, shape, slot, manufacturing, part_parameters, event=None):
    directory.mkdir(parents=True,exist_ok=True)
    sx,sy,sz=slot['stock_size_mm']
    fixture=event['fixture_per_slot'] if event and slot['assembly_id']=='P2' else manufacturing['initial_fixture_per_slot']
    feed=event['feed_cap_mm_min'] if event and slot['assembly_id']=='P2' else manufacturing['initial_feed_cap_mm_min']
    for stage,tid,pitch,allowance in [('rough','T2',3.7,1.25),('finish','T0',1.25,.05)]:
        tool=next(t for t in manufacturing['tools'] if t['id']==tid)
        # Dense plunges are a real peck-milling strategy with safe clear traverses.
        xy=np.array([(float(x),float(y)) for y in np.arange(.25,sy,pitch) for x in np.arange(.25,sx,pitch)])
        z=contacts(shape,xy,tool['diameter_mm'])+allowance
        lines=['G21','G90',f'{tid} M6','M3 S9000','M8']
        for (x,y),height in zip(xy,z):
            height=max(-.05,float(height),float(sz)-tool['stickout_mm']+.2 if stage=='rough' else -.05)
            if height>=sz-.01: continue
            clearance=min(fixture_clearance(x,y,height,tool,fixture),
                          swept_envelope_clearance(np.array([x,y,60.]),np.array([x,y,height]),tool,fixture))
            if clearance<manufacturing['minimum_fixture_clearance_mm']+.1: continue
            lines.extend([f'G0 X{x:.5f} Y{y:.5f} Z60.00000',
                          f'G1 X{x:.5f} Y{y:.5f} Z{height:.5f} F{feed:.2f}',
                          f'G1 X{x:.5f} Y{y:.5f} Z60.00000 F{feed:.2f}'])
        if stage == 'finish':
            p=part_parameters
            for dx in (-1,1):
                for dy in (-1,1):
                    cx=10+p['length_mm']/2+dx*p['hole_x_pitch_mm']/2
                    cy=10+p['width_mm']/2+dy*p['hole_y_pitch_mm']/2
                    ring=p['hole_diameter_mm']/2-tool['diameter_mm']/2-.12
                    lines.extend([f'G0 X{cx+ring:.5f} Y{cy:.5f} Z60.00000',f'G1 X{cx+ring:.5f} Y{cy:.5f} Z-0.05000 F{feed:.2f}'])
                    for theta in np.linspace(0,2*math.pi,129)[1:]:
                        lines.append(f'G1 X{cx+ring*math.cos(theta):.5f} Y{cy+ring*math.sin(theta):.5f} Z-0.05000 F{feed:.2f}')
                    lines.append(f'G1 X{cx+ring:.5f} Y{cy:.5f} Z60.00000 F{feed:.2f}')
        lines.extend(['M9','M5','M30'])
        (directory/(stage+'.nc')).write_text('\n'.join(lines)+'\n')
