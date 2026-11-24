import bpy,sys,pathlib
args=sys.argv[sys.argv.index('--')+1:];blend,out,frame=args
bpy.ops.wm.open_mainfile(filepath=str(pathlib.Path(blend).resolve()),load_ui=False,use_scripts=False)
scene=bpy.context.scene;scene.frame_set(int(frame));out=pathlib.Path(out);out.mkdir(parents=True,exist_ok=True)
scene.cycles.use_denoising=False
scene.render.filepath=str(out/'verification.png');scene.render.image_settings.file_format='PNG';scene.render.image_settings.color_mode='RGBA'
bpy.ops.render.render(write_still=True)
bpy.ops.export_scene.obj(filepath=str(out/'assembly.obj'),use_selection=False,use_mesh_modifiers=False,use_materials=False,axis_forward='Y',axis_up='Z',keep_vertex_order=True)
