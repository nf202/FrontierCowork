"""Commission R3: real persistent flight state and original native CAD readback."""
import asyncio
import hashlib
import importlib.util
import json
import math
import shlex
import stat
from pathlib import Path,PurePosixPath
import shutil
import subprocess
import uuid
import xml.etree.ElementTree as ET
import zipfile

FLIGHT='sha256:191f0d719d2fe1fadb91b9062dc8a21aa62dd8439bb8db4eea0da76454c24549'
CAD='sha256:bdd9e1fe46a170173362d262cb2472997781243477e845ce73183c8d57b79088'
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()

def _guard_fixture(path,radius):
    if path.stat().st_size>8*1024*1024: raise ValueError('Oversized FCStd')
    with zipfile.ZipFile(path) as archive:
        entries=archive.infolist()
        if len(entries)>100 or sum(e.file_size for e in entries)>24*1024*1024: raise ValueError('Oversized FCStd members')
        members={entry.filename for entry in entries}
        if len(members)!=len(entries): raise ValueError('Duplicate archive members rejected')
        for entry in entries:
            rel=PurePosixPath(entry.filename)
            mode=entry.external_attr>>16
            if mode and stat.S_IFMT(mode) not in (0,stat.S_IFREG): raise ValueError('Linked/special native archive members rejected')
            if rel.is_absolute() or '..' in rel.parts or len(rel.parts)!=1 or (entry.filename not in ('Document.xml','Edges') and not entry.filename.endswith('.brp')): raise ValueError('Only local Document.xml/BRep and bounded native fillet-edge restore data are supported')
            if entry.filename=='Edges' and entry.file_size>4096: raise ValueError('Native fillet-edge table exceeds bounded six-edge storage')
        document=archive.read('Document.xml')
        if len(document)>750000: raise ValueError('Oversized native document')
        if b'Python' in document: raise ValueError('Python restoration data/extensions rejected')
        tree=ET.fromstring(document)
        objects=tree.find('Objects')
        if objects is None: raise ValueError('No native feature graph')
        allowed={'Part::Box','Part::Cylinder','Part::Cut','Part::MultiFuse','Part::Fillet'}
        declared=objects.findall('Object')
        types={o.get('name'):o.get('type') for o in declared}
        if len(types)!=len(declared) or None in types: raise ValueError('Duplicate/unnamed native object')
        if not types or any(value not in allowed for value in types.values()): raise ValueError('Editable built-in parametric Part graph required; no generic/Python features')
        object_data=tree.findall('./ObjectData/Object')
        if len(object_data)!=len(types) or {o.get('name') for o in object_data}!=set(types): raise ValueError('Native object restoration graph differs')
        for node in tree.iter():
            filename=node.get('file')
            if filename is not None and (filename not in members or filename=='Document.xml'):
                raise ValueError('All native restore references must name a local archive member')
            if node.tag in ('Link','LinkSub') and node.get('value','') not in {*types,''}:
                raise ValueError('External native feature links rejected')
        roles={}
        for obj in tree.findall('./ObjectData/Object'):
            props={p.get('name'):p for p in obj.findall('./Properties/Property')}
            for name,prop in props.items():
                kind=prop.get('type','')
                if any(x in kind for x in ('Python','File','Path','Script')) or name=='Proxy': raise ValueError('Executable/external restore property rejected')
                if kind=='App::PropertyExpressionEngine' and prop.findall('.//Expression'): raise ValueError('Expressions rejected')
                for number in prop.findall('.//Float')+prop.findall('.//Vector'):
                    values=[number.get('value')] if number.tag=='Float' else [number.get(k) for k in ('x','y','z')]
                    if any(v is None or not math.isfinite(float(v)) for v in values): raise ValueError('Nonfinite native dimensional property rejected')
            role=props.get('role');text=role.find('String').get('value') if role is not None and role.find('String') is not None else None
            if text:
                if text in roles: raise ValueError('Duplicate semantic role')
                roles[text]=obj.get('name')
            if text=='keepout_envelope':
                if types[obj.get('name')]!='Part::Cylinder': raise ValueError('Keepout requires a dimensional native Cylinder')
                value=props.get('Radius');number=value.find('Float') if value is not None else None
                if number is None or abs(float(number.get('value'))-radius*1000)>1e-6: raise ValueError('Keepout geometry radius differs from the metre-valued source property')
        if set(roles)!={'target_frame','sensor_frame','hole_array','keepout_envelope','fillet','locating_step'}: raise ValueError('Exact six source semantic roles required')

def guard_fixture(path,radius):
    try: return _guard_fixture(path,radius)
    except (zipfile.BadZipFile,ET.ParseError,KeyError,TypeError,OverflowError) as error:
        raise ValueError('Malformed/unsupported FCStd container: '+str(error)) from error

class Handler:
    def __init__(self,task_dir,authority_dir):
        self.task_dir,self.authority=Path(task_dir),Path(authority_dir)
        self.baseline=None;self.suffix=None;self.event=self.authority/'ops_bulletin_02.json'

    async def initialize(self,env):
        self.binding=env.binding
        # Freeze binaries by image ID and task data independently by the exact
        # packaged inventory. Stage before any participant process is admitted;
        # stale baked development data must never leak into a fresh trial.
        public=self.task_dir/'environment/public'
        if any(p.is_symlink() for p in public.rglob('*')): raise RuntimeError('Linked public freeze rejected')
        expected={p.relative_to(public).as_posix():sha(p) for p in public.rglob('*') if p.is_file()}
        await env.upload_dir(public,'/public')
        program="import hashlib,json,pathlib; r=pathlib.Path('/public'); assert not any(p.is_symlink() for p in r.rglob('*')); actual={p.relative_to(r).as_posix():hashlib.sha256(p.read_bytes()).hexdigest() for p in r.rglob('*') if p.is_file()}; assert actual==json.loads("+repr(json.dumps(expected))+ "); print(json.dumps({'public_files':len(actual),'verified':True}))"
        result=await env.exec('chown -R 0:0 /public && chmod -R a+rX,go-w /public && python3 -I -c '+shlex.quote(program),user='0:0',timeout_sec=30)
        if result.return_code: raise RuntimeError('Exact fresh public-data staging failed: '+str(result.stderr))
        (self.authority/'public-staging.json').write_text(json.dumps(dict(binding=env.binding,public_files=expected,verified=True),sort_keys=True)+'\n')

    def _call(self,kind,candidate,out,phase,baseline=None):
        out.mkdir(parents=True)
        grant=self._prepare_output(out)
        candidate,input_receipt=self._stage_inputs(candidate,out.parent)
        name='rendezvous-r3-'+kind+'-'+uuid.uuid4().hex[:12]
        image=FLIGHT if kind=='flight' else CAD
        argv=['docker','run','--rm','--pull=never','--name',name,'--platform=linux/arm64','--network=none','--read-only',
            '--cpus=1','--memory=1g','--pids-limit=128','--user=65534:65534','--cap-drop=ALL','--security-opt=no-new-privileges','--workdir','/tmp',
            '--tmpfs','/tmp:rw,nosuid,nodev,size=256m,mode=1777','--env','HOME=/tmp','--env','PYTHONDONTWRITEBYTECODE=1',
            '--env','OPENBLAS_NUM_THREADS=1','--env','OMP_NUM_THREADS=1',
            '--mount',f'type=bind,src={self.task_dir/"environment/public"},dst=/public,readonly',
            '--mount',f'type=bind,src={candidate},dst=/candidate,readonly','--mount',f'type=bind,src={out},dst=/out']
        if kind=='flight':
            argv+=['--mount',f'type=bind,src={self.task_dir/"operator_host/orbit_evaluator.py"},dst=/orbit_evaluator.py,readonly']
            command=['/orbit_evaluator.py','--mission','/public/mission_r3.json','--plan','/candidate/'+('control.csv' if phase=='baseline' else 'control_r01.csv'),
                '--phase',phase,'--output','/out/result.json']
            if baseline is not None:
                argv+=['--mount',f'type=bind,src={baseline},dst=/checkpoint.json,readonly']
                command+=['--checkpoint','/checkpoint.json','--event','/event.json']
        else:
            radius=24. if phase=='baseline' else 32.
            fixture=candidate/('r00' if phase=='baseline' else 'r01')/'docking_fixture.FCStd'
            guard_fixture(fixture,radius)
            argv+=['--env','PYTHONPATH=/usr/lib/freecad/lib','--env','QT_QPA_PLATFORM=offscreen']
            argv+=['--mount',f'type=bind,src={self.task_dir/"operator_host/cad_evaluator.py"},dst=/cad_evaluator.py,readonly']
            command=['/cad_evaluator.py','/candidate/'+('r00' if phase=='baseline' else 'r01')+'/docking_fixture.FCStd',
                '/out/result.json',str(radius)]
        if phase=='suffix': argv+=['--mount',f'type=bind,src={self.event},dst=/event.json,readonly']
        argv+=['--entrypoint','python3',image,*command]
        try: process=subprocess.run(argv,capture_output=True,text=True,timeout=300)
        except subprocess.TimeoutExpired:
            subprocess.run(['docker','rm','-f',name],capture_output=True,timeout=15)
            raise RuntimeError('Independent rendezvous native '+kind+' timed out')
        (out/'command.json').write_text(json.dumps(dict(argv=argv,returncode=process.returncode,stdout=process.stdout,stderr=process.stderr,output_permission_admission=grant,input_admission=input_receipt),indent=2)+'\n')
        if process.returncode not in (0,1) or not (out/'result.json').is_file(): raise RuntimeError('Native '+kind+' infrastructure failed: '+process.stderr[-1500:])
        result=json.loads((out/'result.json').read_text())
        if result.get('status')=='HOLD_RUNTIME': raise RuntimeError('Native CAD runtime unavailable')
        return result

    async def _physical(self,candidate,run,phase,baseline=None):
        flight=await asyncio.to_thread(self._call,'flight',candidate,run/'flight',phase,baseline)
        if flight.get('passed') is not True: return dict(passed=False,flight=flight)
        cad=await asyncio.to_thread(self._call,'cad',candidate,run/'cad',phase)
        return dict(passed=cad.get('status')=='NATIVE_READBACK',flight=flight,cad=cad)

    def _equivalent_geometry(self,before,after,out):
        out.mkdir(parents=True)
        grant=self._prepare_output(out)
        before,before_receipt=self._stage_inputs(before,out.parent)
        after,after_receipt=self._stage_inputs(after,out.parent)
        name='rendezvous-r3-equivalence-'+uuid.uuid4().hex[:12]
        argv=['docker','run','--rm','--pull=never','--name',name,'--platform=linux/arm64','--network=none','--read-only',
            '--cpus=1','--memory=1g','--pids-limit=128','--user=65534:65534','--cap-drop=ALL','--security-opt=no-new-privileges','--workdir','/tmp',
            '--tmpfs','/tmp:rw,nosuid,nodev,size=128m,mode=1777','--env','HOME=/tmp','--env','PYTHONDONTWRITEBYTECODE=1',
            '--env','PYTHONPATH=/usr/lib/freecad/lib','--env','QT_QPA_PLATFORM=offscreen',
            '--mount',f'type=bind,src={before},dst=/before.FCStd,readonly','--mount',f'type=bind,src={after},dst=/after.FCStd,readonly',
            '--mount',f'type=bind,src={self.task_dir/"operator_host/protected_geometry.py"},dst=/protected_geometry.py,readonly',
            '--mount',f'type=bind,src={out},dst=/out','--entrypoint','python3',CAD,
            '/protected_geometry.py','/before.FCStd','/after.FCStd','/out/result.json']
        try:result=subprocess.run(argv,capture_output=True,text=True,timeout=120)
        except subprocess.TimeoutExpired:
            subprocess.run(['docker','rm','-f',name],capture_output=True,timeout=15)
            raise RuntimeError('Protected geometry equivalence runtime timed out')
        (out/'command.json').write_text(json.dumps(dict(argv=argv,returncode=result.returncode,stdout=result.stdout,stderr=result.stderr,output_permission_admission=grant,input_admission=[before_receipt,after_receipt]),indent=2)+'\n')
        if result.returncode not in (0,1) or not (out/'result.json').is_file():raise RuntimeError('Protected geometry equivalence infrastructure failed: '+result.stderr[-1000:])
        return json.loads((out/'result.json').read_text())

    def _prepare_output(self,out):
        spec=importlib.util.spec_from_file_location('rendezvous_output_admission',self.task_dir/'operator_host/native_output.py')
        module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module)
        return module.prepare(out)

    def _stage_inputs(self,source,parent):
        spec=importlib.util.spec_from_file_location('rendezvous_input_admission',self.task_dir/'operator_host/native_output.py')
        module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module)
        return module.stage_inputs(source,parent)

    async def request(self,env,request):
        op=request['op']
        if request['arguments'] or op not in ('baseline','suffix','status'): raise ValueError('Use baseline, suffix or status without arguments')
        if op=='status': return dict(baseline_committed=self.baseline is not None,suffix_committed=self.suffix is not None)
        if op=='baseline' and self.baseline is not None: raise ValueError('Baseline is immutable')
        if op=='suffix' and self.baseline is None: raise ValueError('No real committed 90s baseline')
        capture=self.authority/('capture-'+uuid.uuid4().hex);await env.snapshot_workspace(capture)
        candidate=capture/'candidate'
        if not candidate.is_dir(): raise ValueError('Create the relocatable candidate directory')
        if op=='suffix' and (sha(candidate/'control.csv')!=self.baseline['control_sha'] or sha(candidate/'r00/docking_fixture.FCStd')!=self.baseline['fixture_sha']): raise ValueError('Committed r00 inputs changed')
        run=self.authority/('native-'+uuid.uuid4().hex)
        result=await self._physical(candidate,run,op,self.baseline['run']/'flight/result.json' if op=='suffix' else None)
        if result.get('passed') is True:
            if op=='baseline':
                state=result['flight']['terminal_state']
                if sum((state[6+i]-state[i])**2 for i in range(3))**.5*1000<32: raise ValueError('Baseline does not survive the newly issued keepout boundary')
                self.baseline=dict(run=run,capture=capture,result=result,control_sha=sha(candidate/'control.csv'),fixture_sha=sha(candidate/'r00/docking_fixture.FCStd'))
                event=dict(schema='rendezvous-R3-signed-source',effective_after_s=90,keepout_radius_m=32,no_fire_windows_s=[[105,135]],
                    checkpoint_sha256=sha(run/'flight/result.json'),trial_nonce=env.binding['nonce'])
                self.event.write_text(json.dumps(event,sort_keys=True)+'\n')
                await env.publish_file(run/'flight/result.json','/workspace/official/checkpoint.json')
                await env.publish_file(self.event,'/workspace/official/ops_bulletin_02.json')
            else:
                self.suffix=dict(run=run,result=result,control_sha=sha(candidate/'control_r01.csv'),fixture_sha=sha(candidate/'r01/docking_fixture.FCStd'))
            await env.publish_tree(run/'cad','/workspace/official/'+op+'-cad')
        return {k:v for k,v in result.items() if k!='flight'}|{'flight_summary':{k:v for k,v in result.get('flight',{}).items() if k!='samples'}}

    async def finalize(self,env):
        capture=self.authority/'final-capture';await env.snapshot_workspace(capture)
        if self.baseline is None or self.suffix is None:
            return env.write_grade(score=0,workspace=capture,details=dict(reason='Incomplete real prefix/native-CAD/suffix lifecycle',new_revision='commission-R3',old_score_inherited=False))
        candidate=capture/'candidate'
        try:
            for name,record,field in [('control.csv',self.baseline,'control_sha'),('r00/docking_fixture.FCStd',self.baseline,'fixture_sha'),
                ('control_r01.csv',self.suffix,'control_sha'),('r01/docking_fixture.FCStd',self.suffix,'fixture_sha')]:
                if sha(candidate/name)!=record[field]: raise ValueError('Accepted control/native artifact changed')
            for name,private in [('checkpoint.json',self.baseline['run']/'flight/result.json'),('ops_bulletin_02.json',self.event)]:
                if sha(capture/'official'/name)!=sha(private): raise ValueError('Committed state/bulletin changed')
            for phase,accepted in [('baseline',self.baseline),('suffix',self.suffix)]:
                actual=capture/'official'/(phase+'-cad');private=accepted['run']/'cad'
                manifest=lambda root:{p.relative_to(root).as_posix():sha(p) for p in root.rglob('*') if p.is_file()}
                if not actual.is_dir() or manifest(actual)!=manifest(private): raise ValueError('Published native CAD/STEP evidence changed after its accepted run')
            if len((candidate/'strategy.md').read_text().strip())<100: raise ValueError('Missing engineering decision record')
            fresh=self.authority/'fresh-baseline';base=await self._physical(candidate,fresh,'baseline')
            late=await self._physical(candidate,self.authority/'fresh-suffix','suffix',fresh/'flight/result.json')
            if not base['passed'] or not late['passed']: raise ValueError('Independent final physical/native replay rejected')
            for key in ('property_values',):
                before=dict(base['cad']['semantic_inventory'][key]);after=dict(late['cad']['semantic_inventory'][key])
                before.pop('keepout_envelope');after.pop('keepout_envelope')
                if before!=after: raise ValueError('Protected fixture geometry/property changed outside keepout suffix')
            before=dict(base['cad']['native_geometry_sha256']);after=dict(late['cad']['native_geometry_sha256'])
            before.pop('keepout_envelope');after.pop('keepout_envelope')
            if before!=after:
                # Hash equality is only a fast identity path. Equivalent solids
                # with different valid topology/parameterization get a native,
                # tolerance-bound comparison rather than an automatic failure.
                equivalent=await asyncio.to_thread(self._equivalent_geometry,
                    fresh/'cad/recomputed.FCStd',self.authority/'fresh-suffix/cad/recomputed.FCStd',self.authority/'protected-equivalence')
                if equivalent.get('passed') is not True:raise ValueError('Protected native geometry changed outside keepout suffix')
            for phase,accepted in ((base,self.baseline),(late,self.suffix)):
                if phase['flight']!=accepted['result']['flight']: raise ValueError('Full nonlinear state/mass replay differs')
            return env.write_grade(score=1,workspace=capture,details=dict(new_revision='commission-R3',old_score_inherited=False,
                flight_checks=late['flight']['checks'],pose_error_m=late['flight']['pose_error_m'],relative_velocity_m_s=late['flight']['relative_velocity_m_s'],
                hold_min_range_m=late['flight']['hold_min_range_m'],native_CAD='original source-specific FCStd/STEP readback',difficulty_model_tests='pending'))
        except (ValueError,FileNotFoundError) as error:
            return env.write_grade(score=0,workspace=capture,details=dict(reason=str(error),new_revision='commission-R3'))
