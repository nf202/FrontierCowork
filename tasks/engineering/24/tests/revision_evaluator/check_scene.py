import bpy,bmesh,sys,pathlib,json,math
from mathutils import Vector
from bpy_extras.object_utils import world_to_camera_view
blend,task,out,frame=sys.argv[sys.argv.index('--')+1:];out=pathlib.Path(out);out.mkdir(parents=True,exist_ok=True)
checks={};errors=[]
def require(cond,message):
    if not cond:raise ValueError(message)
def no_render_replacement(scene):
    # An allocated but empty editor cannot replace any rendered frame.
    # Keep the existing compositor rule and reject every nonempty sequencer.
    return not scene.use_nodes and (scene.sequence_editor is None or len(scene.sequence_editor.sequences_all)==0)
try:
    bpy.ops.wm.open_mainfile(filepath=blend,load_ui=False,use_scripts=False)
    s=bpy.context.scene;spec=json.loads((pathlib.Path(task)/'vision/export_spec.json').read_text());s.frame_set(int(frame))
    require(not bpy.data.libraries and not bpy.data.texts,'no linked libraries or embedded scripts')
    require(no_render_replacement(s),'no compositor/sequencer replacement')
    for collection in [bpy.data.objects,bpy.data.materials,bpy.data.worlds,bpy.data.scenes,bpy.data.node_groups]:
        for item in collection:require(not item.animation_data or not item.animation_data.drivers,'no drivers')
    for im in bpy.data.images:require(im.source=='GENERATED' or im.packed_file is not None or im.type=='RENDER_RESULT','no external image')
    require(not bpy.data.cache_files and not bpy.data.volumes and not bpy.data.sounds,'no external cache/media')
    require(s.render.engine=='CYCLES' and s.cycles.device=='CPU','Cycles CPU required')
    require(s.cycles.samples==16,'samples16 required')
    require((s.render.resolution_x,s.render.resolution_y,s.render.resolution_percentage)==(640,480,100),'resolution')
    require(s.view_settings.view_transform=='Standard' and s.view_settings.look=='Medium High Contrast' and s.view_settings.exposure==0 and s.view_settings.gamma==1,'color management')
    cam=s.camera;require(cam and cam.data.type=='ORTHO','camera type');camera_position=cam.matrix_world.translation;require(camera_position.x>0 and camera_position.y<0 and camera_position.z>=.2,'camera position')
    require(any(o.type=='LIGHT' and not o.hide_render and o.data.type=='AREA' and o.data.energy>=50 for o in s.objects),'area illumination')
    for name,rule in spec['required_meshes'].items():
        o=s.objects.get(name);require(o and o.type=='MESH' and not o.hide_render and o.visible_camera and not o.is_holdout and not o.is_shadow_catcher and len(o.modifiers)==0,name+' editable camera-visible mesh')
        bm=bmesh.new();bm.from_mesh(o.data);require(all(e.is_manifold for e in bm.edges),name+' closed solid mesh');volume=abs(bm.calc_volume(signed=True))*abs(o.matrix_world.determinant());bm.free()
        expected=math.pi*(.045**2-.024**2)*.06 if name=='manifold_shell' else math.prod(rule['dimensions']);require(.95*expected<=volume<=1.05*expected,name+' solid volume')
        adjacency={v.index:set() for v in o.data.vertices}
        for e in o.data.edges:a,b=e.vertices;adjacency[a].add(b);adjacency[b].add(a)
        seen=set();todo=[0]
        while todo:
            i=todo.pop()
            if i not in seen:seen.add(i);todo.extend(adjacency[i]-seen)
        require(len(seen)==len(adjacency),name+' connected solid')
        pts=[o.matrix_world@Vector(v) for v in o.bound_box];lo=Vector(tuple(min(v[k] for v in pts) for k in range(3)));hi=Vector(tuple(max(v[k] for v in pts) for k in range(3)));centre=(lo+hi)/2;dim=hi-lo
        target=rule.get('center',rule.get('center_frame1' if int(frame)==1 else 'center_frame33'))
        require(max(abs(centre[k]-target[k]) for k in range(3))<=.001,name+' centre');require(max(abs(dim[k]-rule['dimensions'][k]) for k in range(3))<=.001,name+' bounds')
        projected=[world_to_camera_view(s,cam,p) for p in pts];require(all(.03<=p.x<=.97 and .03<=p.y<=.97 and p.z>0 for p in projected),name+' camera framing')
        require((max(p.x for p in projected)-min(p.x for p in projected))*(max(p.y for p in projected)-min(p.y for p in projected))>=.0005,name+' projected size')
        require(len(o.data.polygons)>0 and len(o.data.materials)>0,name+' material missing')
        for idx in {p.material_index for p in o.data.polygons}:
            m=o.material_slots[idx].material;require(m and m.use_nodes,name+' material nodes');outputs=[n for n in m.node_tree.nodes if n.type=='OUTPUT_MATERIAL' and n.is_active_output];require(len(outputs)==1 and outputs[0].inputs['Surface'].is_linked,name+' surface');bs=outputs[0].inputs['Surface'].links[0].from_node;require(bs.type=='BSDF_PRINCIPLED',name+' principled')
            for socket in ['Base Color','Metallic','Roughness','Alpha','Transmission','Emission']:require(not bs.inputs[socket].is_linked,name+' linked shader override')
            require(max(abs(bs.inputs['Base Color'].default_value[k]-rule['color'][k]) for k in range(3))<=.06,name+' material color');require(.3<=bs.inputs['Metallic'].default_value<=1 and .2<=bs.inputs['Roughness'].default_value<=.6,name+' finish');require(bs.inputs['Alpha'].default_value==1 and bs.inputs['Transmission'].default_value==0 and max(bs.inputs['Emission'].default_value[:3])==0,name+' opacity')
        checks[name]={'center':list(centre),'dimensions':list(dim),'polygons':len(o.data.polygons)}
    shell=s.objects['manifold_shell'];inv=shell.matrix_world.inverted()
    ray_points=[(x,y,math.hypot(x,y)>.024) for x in [-.034,-.017,0,.017,.034] for y in [-.034,-.017,0,.017,.034] if math.hypot(x,y)<.044 and abs(math.hypot(x,y)-.024)>.001]
    ray_points += [(r*math.cos(i*math.pi/18),r*math.sin(i*math.pi/18),r>.024) for i in range(36) for r in [.016,.029,.039]]
    for x,y,hit_expected in ray_points:
        hit=shell.ray_cast(inv@Vector((x,y,.12)),inv.to_3x3()@Vector((0,0,-1)))[0];require(hit==hit_expected,'open bore/solid annulus at '+str((x,y)))
    for f,expected_x in [(1,-.08),(33,-.048)]:
        s.frame_set(f);tab=s.objects['witness_tab'];require(abs(tab.matrix_world.translation.x-expected_x)<=.001,'witness tab frame animation')
    s.frame_set(int(frame))
    # Test visibility using several physical surface samples, not object names alone.
    deps=bpy.context.evaluated_depsgraph_get()
    for name in spec['required_meshes']:
        o=s.objects[name];visible=0
        for p in o.data.polygons:
            target=o.matrix_world@p.center;direction=(cam.matrix_world.to_quaternion()@Vector((0,0,-1))).normalized();origin=target-direction*2;hit,loc,normal,index,obj,matrix=s.ray_cast(deps,origin,direction,distance=3)
            if hit and obj.original==o:visible+=1
        require(visible>=1,name+' occluded')
    s.cycles.use_denoising=False;s.render.filepath=str(out/'verification.png');s.render.image_settings.file_format='PNG';s.render.image_settings.color_mode='RGBA';bpy.ops.render.render(write_still=True)
    bpy.ops.export_scene.obj(filepath=str(out/'assembly.obj'),use_selection=False,use_mesh_modifiers=False,use_materials=False,axis_forward='Y',axis_up='Z',keep_vertex_order=True)
except Exception as e:errors.append(str(e))
(out/'scene_report.json').write_text(json.dumps({'pass':not errors,'errors':errors,'parts':checks},indent=2))
print(json.dumps({'scene_pass':not errors,'errors':errors}))
