"""Record exact public/grader bytes and original-asset replacement audit."""
import pathlib,hashlib,json,subprocess,datetime
root=pathlib.Path(__file__).resolve().parents[1];review=root.parents[1]/'reviews/24'
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def inv(base):return [{'path':str(p.relative_to(base)),'bytes':p.stat().st_size,'sha256':sha(p)} for p in sorted(base.rglob('*')) if p.is_file() and '__pycache__' not in p.parts]
def save(p,v):p.parent.mkdir(parents=True,exist_ok=True);p.write_text(json.dumps(v,indent=2)+'\n')
public=inv(root/'public');save(root/'PUBLIC_INVENTORY.json',{'schema':'file-inventory/v1','root':'public','files':public})
runtime_names=['runtime/session_ops.py','runtime/grader_process.py','runtime/images.json','runtime/PUBLIC_INTERFACE.md']
save(root/'RUNTIME_INVENTORY.json',{'schema':'file-inventory/v1','revision':'20261012-original-runtime-r2','files':[{'path':name,'sha256':sha(root/name),'bytes':(root/name).stat().st_size} for name in runtime_names]})
names=['private/evaluate.py','private/check_scene.py','tests/test.sh','tests/entry.py','tests/docker-compose.yaml','private/reference.py','private/reference_scene.py','private/generate_measurements.py','private/audit_images.py','private/freeze.py','private/make_ready.py','private/PROVENANCE.md','runtime/session_ops.py','runtime/grader_process.py','runtime/images.json','runtime/PUBLIC_INTERFACE.md','RUNTIME_INVENTORY.json','environment/Dockerfile','environment/Verifier.Dockerfile','environment/docker-compose.yaml','solution/solve.sh','solution/reference.py','solution/reference_scene.py','task.toml','instruction.md']
files=[root/name for name in names]
save(root/'PRIVATE_INVENTORY.json',{'schema':'file-inventory/v1','files':[{'path':str(p.relative_to(root)),'sha256':sha(p),'bytes':p.stat().st_size} for p in files]})
old=root.parents[2]/'_repairs/task30_delivery_20261008/public/starter'
oldnames=['vision/reference_render.png','vision/floor_plan.png','vision/export_spec.json','finish/panel_sanded_01.png','finish/panel_sanded_02.png','finish/panel_sanded_03.png','finish/panel_painted.png','finish/panel_unpainted.png','finish/algorithm_spec.md']
original=[{'path':str(old/name),'sha256':sha(old/name)} for name in oldnames]
overlap=[o for o in original if o['sha256'] in {x['sha256'] for x in public}]
save(review/'ASSET_REPLACEMENT_AUDIT.json',{'complete':not overlap,'all_original_named_assets_checked':len(original),'old_assets':original,'old_hashes_present_in_public':overlap,'authored_generators':['private/generate_measurements.py','private/reference_scene.py'],'public_inventory_sha256':sha(root/'PUBLIC_INVENTORY.json'),'all_public_specifications_newly_authored':True,'raw_image_pixel_derivation':'No original images read; coordinate functions generate calibration/defect arrays, Blender creates new mechanical mesh rendering.'})
print(json.dumps({'public_files':len(public),'no_original_asset_hash_reused':not overlap}))
