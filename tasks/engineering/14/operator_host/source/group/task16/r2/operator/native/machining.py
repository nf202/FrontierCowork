"""Strict NC consumption and finite-cutter replay against actual native CAD."""
import json
import math
import re
import numpy as np
from target_geometry import contacts, native_heightfield, parameters


def parse_nc(path):
    if path.stat().st_size > 20*1024*1024:
        raise ValueError('NC exceeds bounded input size')
    position = np.array([0.,0.,60.])
    tool = None; feed = None; spindle = False; rpm = None; coolant = False
    metric = False; absolute = False; done = False; moves = []
    for number,line in enumerate(path.read_text().splitlines(),1):
        line = line.split(';',1)[0].strip().upper()
        if not line:
            continue
        if done:
            raise ValueError(f'NC content after M30 at line {number}')
        tokens = re.findall(r'[GMTXYZFS][-+]?\d+(?:\.\d+)?', line)
        if ''.join(tokens) != re.sub(r'\s+','',line):
            raise ValueError(f'unsupported NC syntax at line {number}')
        words = {}
        for token in tokens:
            letter,value = token[0],float(token[1:])
            if letter in words:
                raise ValueError('duplicate NC word')
            words[letter] = value
        if set(words) == {'G'} and words['G'] in (21,90):
            metric = metric or words['G'] == 21; absolute = absolute or words['G'] == 90
            continue
        if 'T' in words:
            if set(words) != {'T','M'} or words['M'] != 6 or words['T'] != int(words['T']):
                raise ValueError('tool change must be Tn M6')
            tool = 'T'+str(int(words['T'])); continue
        if 'M' in words:
            m = words['M']
            if m == 3 and set(words) == {'M','S'}:
                spindle,rpm = True,words['S']
            elif m in (5,8,9,30) and set(words) == {'M'}:
                if m == 5: spindle = False
                if m == 8: coolant = True
                if m == 9: coolant = False
                if m == 30: done = True
            else:
                raise ValueError('unsupported M command')
            continue
        if words.get('G') not in (0,1) or not {'X','Y','Z'}.issubset(words) or set(words)-{'G','X','Y','Z','F'}:
            raise ValueError('motions must use explicit G0/G1 XYZ')
        if not metric or not absolute or tool is None:
            raise ValueError('G21/G90/tool must precede motion')
        if 'F' in words: feed = words['F']
        end = np.array([words['X'],words['Y'],words['Z']])
        if not np.isfinite(end).all(): raise ValueError('non-finite NC motion')
        moves.append({'line':number,'mode':int(words['G']),'a':position.copy(),'b':end.copy(),
                      'tool':tool,'feed':feed,'spindle':spindle,'rpm':rpm,'coolant':coolant})
        position = end
    if not done or not moves:
        raise ValueError('complete NC program with M30 required')
    return moves


def fixture_clearance(x, y, z, tool, fixture):
    lo,hi = np.array(fixture['min_mm']),np.array(fixture['max_mm'])
    def cylinder_distance(radius, bottom, top):
        dz = max(lo[2]-top,bottom-hi[2],0)
        dx = max(lo[0]-x,x-hi[0],0)
        dy = max(lo[1]-y,y-hi[1],0)
        radial = max(math.hypot(dx,dy)-radius,0)
        return math.hypot(radial,dz)
    return min(cylinder_distance(tool['diameter_mm']/2,z,z+tool['stickout_mm']),
               cylinder_distance(tool['holder_radius_mm'],z+tool['stickout_mm'],z+tool['stickout_mm']+40))


def swept_envelope_clearance(a,b,tool,fixture):
    lo,hi=np.array(fixture['min_mm']),np.array(fixture['max_mm'])
    distances=[]
    for radius,zoffset,extent in [(tool['diameter_mm']/2,0,tool['stickout_mm']),
                                  (tool['holder_radius_mm'],tool['stickout_mm'],40)]:
        lower=np.array([min(a[0],b[0])-radius,min(a[1],b[1])-radius,min(a[2],b[2])+zoffset])
        upper=np.array([max(a[0],b[0])+radius,max(a[1],b[1])+radius,max(a[2],b[2])+zoffset+extent])
        distances.append(float(np.linalg.norm(np.maximum(np.maximum(lo-upper,lower-hi),0))))
    return min(distances)


def replay(slot_dir, shape, slot, contract, drawing, dimensions, event=None, write_stock=False):
    tools = {tool['id']:tool for tool in contract['tools']}
    sx,sy,sz = slot['stock_size_mm']
    x = np.arange(.5,sx,1.0); y = np.arange(.5,sy,1.0)
    stock = np.full((len(y),len(x)),float(sz))
    target = native_heightfield(shape,x,y)
    fixture = event['fixture_per_slot'] if event and slot['assembly_id']=='P2' else contract['initial_fixture_per_slot']
    feed_cap = event['feed_cap_mm_min'] if event and slot['assembly_id']=='P2' else contract['initial_feed_cap_mm_min']
    issues = []; stages = {}; engaged_total = 0; contact_total = 0; through_cuts = []
    for stage in ('rough','finish'):
        moves = parse_nc(slot_dir/(stage+'.nc'))
        before = stock.copy(); engaged = 0; samples_by_tool = {}; holders_by_tool = {}
        for move in moves:
            tool = tools.get(move['tool'])
            if tool is None: raise ValueError('unknown tool')
            a,b = move['a'],move['b']
            if any(not limits[0] <= float(v) <= limits[1] for v,limits in zip(b,contract['machine_limits_mm'])):
                raise ValueError('machine envelope exceeded')
            xy_length = float(np.linalg.norm(b[:2]-a[:2]))
            if move['mode']==0 and xy_length>1e-8 and min(a[2],b[2])<contract['safe_z_mm']-1e-8:
                issues.append(f'{stage}:{move["line"]}: lateral rapid below safe Z')
            if swept_envelope_clearance(a,b,tool,fixture)<contract['minimum_fixture_clearance_mm']-1e-6:
                issues.append(f'{stage}:{move["line"]}: continuous cutter/holder envelope clearance')
            low=min(a[2],b[2])
            if low>=sz: continue
            if move['mode']==0:
                issues.append(f'{stage}:{move["line"]}: rapid enters stock height envelope'); continue
            if not move['spindle'] or move['rpm']!=contract['spindle_rpm'] or not move['coolant']:
                issues.append(f'{stage}:{move["line"]}: cutting spindle/coolant state')
            if not move['feed'] or not 0<move['feed']<=feed_cap:
                issues.append(f'{stage}:{move["line"]}: material feed cap')
            if move['tool'] not in contract[stage+'_tools']:
                issues.append(f'{stage}:{move["line"]}: wrong stage tool')
            # A midpoint cylinder enlarged by half the XY segment length contains
            # the entire swept cutter. Using the lowest Z makes this conservative
            # for slopes and vertical plunges as well as planar moves.
            diameter=math.ceil((tool['diameter_mm']+xy_length)*1000)/1000
            samples_by_tool.setdefault((move['tool'],diameter),[]).append([(a[0]+b[0])/2,(a[1]+b[1])/2,low])
            holder_diameter=math.ceil((2*tool['holder_radius_mm']+xy_length)*1000)/1000
            holders_by_tool.setdefault((move['tool'],holder_diameter),[]).append([(a[0]+b[0])/2,(a[1]+b[1])/2,low+tool['stickout_mm']])
            # Before cutting this segment, a finite holder must clear the actual
            # evolving stock. Its entire XY sweep uses an enclosing midpoint disk.
            mx,my=(a[:2]+b[:2])/2
            hx=np.where(abs(x-mx)<=holder_diameter/2)[0]
            hy=np.where(abs(y-my)<=holder_diameter/2)[0]
            if len(hx) and len(hy):
                hxx,hyy=np.meshgrid(x[hx],y[hy])
                footprint=(hxx-mx)**2+(hyy-my)**2<=(holder_diameter/2)**2+1e-9
                region=stock[np.ix_(hy,hx)]
                if np.any(footprint & (region>low+tool['stickout_mm']+.001)):
                    issues.append(f'{stage}:{move["line"]}: holder intersects current stock')
            cx=np.where(abs(x-mx)<=diameter/2)[0]
            cy=np.where(abs(y-my)<=diameter/2)[0]
            if len(cx) and len(cy):
                cxx,cyy=np.meshgrid(x[cx],y[cy])
                footprint=(cxx-mx)**2+(cyy-my)**2<=(diameter/2)**2+1e-9
                if np.any(footprint & (stock[np.ix_(cy,cx)]>low+tool['cutting_length_mm']+.001)):
                    issues.append(f'{stage}:{move["line"]}: non-cutting shank enters current stock')
            if low<=.18:
                ta,tb=0.,1.
                if abs(b[2]-a[2])>1e-9:
                    crossing=(.18-a[2])/(b[2]-a[2])
                    if b[2]>a[2]:tb=min(tb,crossing)
                    else:ta=max(ta,crossing)
                if ta<=tb:
                    through_cuts.append((a[:2]+(b[:2]-a[:2])*ta,a[:2]+(b[:2]-a[:2])*tb,tool['diameter_mm']/2))
            radius=tool['diameter_mm']/2
            ix=np.where((x>=min(a[0],b[0])-radius)&(x<=max(a[0],b[0])+radius))[0]
            iy=np.where((y>=min(a[1],b[1])-radius)&(y<=max(a[1],b[1])+radius))[0]
            if not len(ix) or not len(iy):continue
            xx,yy=np.meshgrid(x[ix],y[iy]); delta=b[:2]-a[:2]
            if xy_length<1e-10:
                footprint=(xx-a[0])**2+(yy-a[1])**2<=radius**2+1e-9
                lower=np.full(xx.shape,max(0,low))
            else:
                projection=((xx-a[0])*delta[0]+(yy-a[1])*delta[1])/(xy_length**2)
                perpendicular=(xx-a[0]-projection*delta[0])**2+(yy-a[1]-projection*delta[1])**2
                spread=np.sqrt(np.maximum(radius**2-perpendicular,0))/xy_length
                t0=np.maximum(0,projection-spread);t1=np.minimum(1,projection+spread)
                footprint=(perpendicular<=radius**2+1e-9)&(t0<=t1)
                lower=np.maximum(0,np.minimum(a[2]+(b[2]-a[2])*t0,a[2]+(b[2]-a[2])*t1))
            region=stock[np.ix_(iy,ix)]
            if np.any(footprint & (region>lower+.001)):engaged+=1
            stock[np.ix_(iy,ix)]=np.where(footprint,np.minimum(region,lower),region)
        maximum_gouge=0.
        for (tid,diameter),points in samples_by_tool.items():
            points=np.array(points); contact=contacts(shape,points[:,:2],diameter)
            maximum_gouge=max(maximum_gouge,float(np.max(contact-points[:,2])))
            contact_total+=len(points)
        mesh_margin=contract['stock_simulation']['native_surface_tessellation_mm']
        if maximum_gouge+mesh_margin>contract['stock_simulation']['maximum_gouge_mm']:
            issues.append(f'{stage}: native cutter contact gouge {maximum_gouge:.6f}')
        maximum_holder_penetration=-float('inf')
        for (tid,diameter),points in holders_by_tool.items():
            points=np.array(points); contact=contacts(shape,points[:,:2],diameter)
            maximum_holder_penetration=max(maximum_holder_penetration,float(np.max(contact-points[:,2])))
        if maximum_holder_penetration+mesh_margin>.001:
            issues.append(f'{stage}: native holder-target interference {maximum_holder_penetration:.6f}')
        removed=float(np.sum(before-stock))
        if removed<(sx*sy*sz*.03 if stage=='rough' else 20): issues.append(stage+': insufficient actual new material removal')
        if not engaged: issues.append(stage+': no material-engaged cutting')
        stages[stage]={'motion_segments':len(moves),'engaged_cut_points':engaged,'removed_mm3':removed,
                       'native_ocl_contact_samples':sum(map(len,samples_by_tool.values())),
                       'native_ocl_holder_samples':sum(map(len,holders_by_tool.values())),
                       'maximum_native_holder_penetration_mm':maximum_holder_penetration,
                       'native_surface_error_allowance_mm':mesh_margin,
                       'maximum_native_contact_gouge_mm':maximum_gouge}
        engaged_total+=engaged
    # The complete grid is checked. Boundary bands do not exempt holes or ribs.
    residual=np.maximum(stock-target,0); gouge=np.maximum(target-stock,0)
    if float(residual.mean())>contract['stock_simulation']['maximum_residual_mean_mm']:
        issues.append('full-grid mean residual stock')
    # Native cutter envelope defines the physically reachable finish surface.
    xx,yy=np.meshgrid(x,y)
    reachable=contacts(shape,np.column_stack([xx.ravel(),yy.ravel()]),4).reshape(target.shape)
    if float(np.max(stock-np.maximum(reachable,0)))>contract['stock_simulation']['maximum_residual_height_mm']:
        issues.append('reachable-surface maximum residual stock')
    if float(gouge.max())>.25: issues.append('stock grid shows target material gouge')
    if float(np.sum(sz-stock))/(sx*sy*sz)<contract['stock_simulation']['minimum_removed_fraction']:
        issues.append('minimum total stock removal')
    p=parameters(drawing,dimensions,slot)
    hole_checks=[]
    for dx in (-1,1):
        for dy in (-1,1):
            cx=10+p['length_mm']/2+dx*p['hole_x_pitch_mm']/2
            cy=10+p['width_mm']/2+dy*p['hole_y_pitch_mm']/2
            ix=int(np.argmin(abs(x-cx)));iy=int(np.argmin(abs(y-cy)))
            fine=np.arange(-p['hole_diameter_mm']/2,p['hole_diameter_mm']/2+.001,.15)
            fx,fy=np.meshgrid(fine+cx,fine+cy)
            required=(fx-cx)**2+(fy-cy)**2 <= (p['hole_diameter_mm']/2-.18)**2
            covered=np.zeros(required.shape,dtype=bool)
            for start,end,pr in through_cuts:
                if max(start[0],end[0])+pr<cx-p['hole_diameter_mm']/2 or min(start[0],end[0])-pr>cx+p['hole_diameter_mm']/2 or max(start[1],end[1])+pr<cy-p['hole_diameter_mm']/2 or min(start[1],end[1])-pr>cy+p['hole_diameter_mm']/2:continue
                delta=end-start; length2=float(delta@delta)
                fraction=np.clip(((fx-start[0])*delta[0]+(fy-start[1])*delta[1])/max(length2,1e-15),0,1)
                covered |= (fx-start[0]-fraction*delta[0])**2+(fy-start[1]-fraction*delta[1])**2<=pr**2+1e-9
            coverage=float(np.count_nonzero(covered & required)/np.count_nonzero(required))
            clear=float(stock[iy,ix])<=.18 and coverage>=.995
            hole_checks.append({'center_mm':[cx,cy],'stock_height_mm':float(stock[iy,ix]),'critical_bore_coverage':coverage,'through':clear})
            if not clear: issues.append('through bore not opened')
    if write_stock:
        np.savez_compressed(slot_dir/'stock.npz',x_mm=x,y_mm=y,z_mm=stock)
    else:
        with np.load(slot_dir/'stock.npz',allow_pickle=False) as submitted:
            if set(submitted.files)!={'x_mm','y_mm','z_mm'} or not np.array_equal(submitted['x_mm'],x) or not np.array_equal(submitted['y_mm'],y) or submitted['z_mm'].shape!=stock.shape or not np.isfinite(submitted['z_mm']).all() or np.max(abs(submitted['z_mm']-stock))>.02:
                issues.append('submitted stock differs from independent actual NC replay')
    return {'passed':not issues,'issues':issues[:80],'stages':stages,'engaged_cut_points':engaged_total,
            'native_contact_samples':contact_total,'mean_residual_mm':float(residual.mean()),
            'max_grid_gouge_mm':float(gouge.max()),'hole_checks':hole_checks,
            'stock_dimensions':list(stock.shape),'target_volume_native_mm3':shape.Volume}
