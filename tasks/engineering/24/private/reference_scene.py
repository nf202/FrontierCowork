"""Private constructive witness. Never copied into agent image or public mount."""
import bpy,math,sys,pathlib
from mathutils import Vector
args=sys.argv[sys.argv.index('--')+1:];dest=pathlib.Path(args[0]);dest.mkdir(parents=True,exist_ok=True)
variant=len(args)>1 and args[1]=='alternative'
bpy.ops.object.select_all(action='SELECT');bpy.ops.object.delete(use_global=False)
def mat(name,color):
    m=bpy.data.materials.new(name);m.use_nodes=True;b=m.node_tree.nodes.get('Principled BSDF');b.inputs['Base Color'].default_value=(*color,1);b.inputs['Metallic'].default_value=.55;b.inputs['Roughness'].default_value=.32
    return m
def cube(name,loc,size,color):
    bpy.ops.mesh.primitive_cube_add(size=1,location=loc);o=bpy.context.object;o.name=name;o.dimensions=size;bpy.ops.object.transform_apply(location=False,rotation=False,scale=True);o.data.materials.append(mat(name+'_metal',color));return o
cube('fixture_base',(0,0,.01),(.24,.16,.02),(.22,.27,.32));cube('clamp_left',(-.079,.025,.035),(.034,.03,.03),(.85,.57,.10));cube('clamp_right',(.079,.025,.035),(.034,.03,.03),(.85,.57,.10))
tab=cube('witness_tab',(-.08,-.06,.025),(.018,.012,.01),(.75,.18,.07));tab.keyframe_insert('location',frame=1);tab.location.x=-.048;tab.keyframe_insert('location',frame=33)
for fc in tab.animation_data.action.fcurves:
    for kp in fc.keyframe_points:kp.interpolation='LINEAR'
n=96 if variant else 64;v=[];f=[]
for z,r in [(.02,.045),(.08,.045),(.02,.024),(.08,.024)]:
    for i in range(n):a=i*2*math.pi/n;v.append((r*math.cos(a),r*math.sin(a),z))
for i in range(n):
    j=(i+1)%n;f.extend([(i,j,n+j,n+i),(2*n+i,3*n+i,3*n+j,2*n+j),(n+i,n+j,3*n+j,3*n+i),(i,2*n+i,2*n+j,j)])
mesh=bpy.data.meshes.new('machined_ring');mesh.from_pydata(v,[],f);mesh.update();o=bpy.data.objects.new('manifold_shell',mesh);bpy.context.collection.objects.link(o);o.data.materials.append(mat('anodized_blue',(.12,.35,.60)))
bpy.ops.object.camera_add(location=(.36,-.43,.36) if not variant else (.40,-.46,.42));cam=bpy.context.object;cam.name='inspection_camera';cam.rotation_euler=(Vector((0,0,.025))-cam.location).to_track_quat('-Z','Y').to_euler();cam.data.type='ORTHO';cam.data.ortho_scale=.37 if not variant else .39;bpy.context.scene.camera=cam
bpy.ops.object.light_add(type='AREA',location=(.4,-.5,1.8));bpy.context.object.data.energy=65;bpy.context.object.data.shape='DISK';bpy.context.object.data.size=1.2
scene=bpy.context.scene;scene.render.engine='CYCLES';scene.cycles.device='CPU';scene.cycles.samples=16;scene.cycles.use_denoising=False;scene.cycles.seed=0;scene.render.resolution_x=640;scene.render.resolution_y=480;scene.render.resolution_percentage=100;scene.world.color=(.12,.12,.12);scene.view_settings.view_transform='Standard';scene.view_settings.look='Medium High Contrast';scene.view_settings.exposure=0;scene.view_settings.gamma=1;scene.frame_set(1)
scene.use_nodes=False;scene.sequence_editor_clear()
bpy.ops.wm.save_as_mainfile(filepath=str(dest/'fixture.blend'))
