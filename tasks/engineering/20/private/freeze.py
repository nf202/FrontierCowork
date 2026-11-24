import datetime,hashlib,json
from pathlib import Path
ROOT=Path(__file__).resolve().parent.parent
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def files(root):return {str(p.relative_to(root)):sha(p) for p in sorted(root.rglob('*')) if p.is_file() and '__pycache__' not in p.parts}
def write(p,data):p.write_text(json.dumps(data,indent=2,sort_keys=True)+'\n')
write(ROOT/'PUBLIC_INVENTORY.json',{'schema':'riverbend.public-inventory/v1','files':files(ROOT/'public'),'instruction_sha256':sha(ROOT/'instruction.md'),'interface_sha256':sha(ROOT/'public_interface.md')})
names=['evaluate.py','grade_launch.py','validate_traffic.py','validate_traffic_v2.py','worker_guard.py','issue_event.py','incident.json','operator_hooks.py','session.py']
write(ROOT/'PRIVATE_INVENTORY.json',{'schema':'riverbend.private-inventory/v1','files':{n:sha(ROOT/'private'/n) for n in names},'builder_and_qualification_sources':{p.name:sha(p) for p in sorted((ROOT/'private').iterdir()) if p.is_file()},'tests':files(ROOT/'tests')})
write(ROOT/'ORIGINAL_ASSETS.json',{'schema':'riverbend.original-assets/v1','generator':{'path':'build.py','sha256':sha(ROOT/'build.py')},'license':'CC0-1.0','source_seed':12062026,'external_benchmark_input_count':0,'upstream_baseline_csv_included':False,'assets':[{'path':'public/inputs/'+name,'sha256':digest,'origin':'Original fictional Riverbend generation. Network compiled from our original node/edge XML by SUMO netconvert.','license':'CC0-1.0'} for name,digest in files(ROOT/'public/inputs').items()],'network_generation_argv':['netconvert','--node-files','riverbend.nod.xml','--edge-files','riverbend.edg.xml','--output-file','riverbend.net.xml','--no-turnarounds','true','--tls.default-type','static'],'contract_origin':'Written for Riverbend. Thermal fit/safety metrics retain locally authored quality thresholds; operating month/weather/occupancy/flow/temperature/tariff and road geometry/requests are newly authored. No benchmark task_spec copied.','implementation_reuse_inventory':'CODE_REUSE.json'})
print(sha(ROOT/'PUBLIC_INVENTORY.json'))
