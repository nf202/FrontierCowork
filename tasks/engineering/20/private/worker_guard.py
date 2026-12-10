"""Independent exact native worker command/receipt validation."""
import datetime
from pathlib import Path
MODES={'baseline_energy':'energy:baseline','baseline_traffic':'traffic','energy_policy':'energy:energy_policy','demand_policy':'energy:demand_policy','incident_energy':'energy:demand_policy','checkpoint_control':'traffic','incident_traffic':'traffic'}
def command_valid(argv,directory,public,python_executable):
    if not isinstance(argv,list) or len(argv)<10 or len(argv)%2 or any(not isinstance(v,str) for v in argv):return False
    if argv[0] not in ('/usr/bin/python3',python_executable) or argv[1:3]!=['-I','-S'] or argv[3] not in ('/public/launch.py',str(public/'launch.py')):return False
    args=dict(zip(argv[4::2],argv[5::2]));required={'--worker','--submission','--output'}
    if directory in ('incident_energy','incident_traffic'):required.add('--events')
    if directory in ('checkpoint_control','incident_traffic'):required.add('--resume')
    if len(args)!=(len(argv)-4)//2 or set(args)!=required or args.get('--worker')!=MODES.get(directory):return False
    for key,value in args.items():
        if key!='--worker' and (not Path(value).is_absolute() or '..' in Path(value).parts):return False
    output=Path(args['--output']);submission=Path(args['--submission'])
    if output.name!=directory or submission.name!='design.json' or submission.parent.name!='submission':return False
    if '--resume' in args and Path(args['--resume'])!=output.parent/'baseline_traffic':return False
    if '--events' in args and Path(args['--events'])!=submission.parent.parent/'inbox/events.json':return False
    return True
def valid(receipt,directory,public,python_executable,source_hashes,native_design,inventory):
    try:
        return receipt.get('schema')=='campus-response.native-worker-exit/v2' and receipt.get('wait_completed') is True and receipt.get('exit_code')==0 and receipt.get('public_source_sha256')==source_hashes and receipt.get('native_design_sha256')==native_design and receipt.get('artifacts')==inventory and bool(receipt.get('worker_instance')) and datetime.datetime.fromisoformat(receipt['ended_utc'])>datetime.datetime.fromisoformat(receipt['started_utc']) and command_valid(receipt.get('argv'),directory,public,python_executable)
    except (TypeError,ValueError,KeyError):return False
