"""Original Authority methods with native child execution transported to Docker.

No private host directory is mounted into the participant. Native children get
only immutable checker/public code and their copied candidate temporary inputs,
not the authority ledger or key. Scientific geometry/traffic functions are the
unchanged selected source modules.
"""
import asyncio
import importlib.util
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import uuid

IMAGE = "sha256:bdd9e1fe46a170173362d262cb2472997781243477e845ce73183c8d57b79088"


class Handler:
    def __init__(self, task_dir, authority_dir):
        self.task_dir = Path(task_dir)
        self.authority = Path(authority_dir)
        self.root = self.authority / "native-source"
        shutil.copytree(self.task_dir / "operator_host/source", self.root)
        # Canonical original imports are episode-local; never reuse another
        # trial's patched native callbacks or evaluator source/authority root.
        import _imp
        _imp.acquire_lock()
        missing=object();aliases={name:sys.modules.get(name,missing) for name in ('core','service')}
        old_path=list(sys.path)
        try:
            def load(name,path):
                spec=importlib.util.spec_from_file_location(name,path)
                module=importlib.util.module_from_spec(spec);sys.modules[name]=module;spec.loader.exec_module(module)
                return module
            core=load('core',self.root/'evaluator/core.py')
            service=load('service',self.root/'evaluator/service.py')
        finally:
            sys.path[:]=old_path
            for name,previous in aliases.items():
                if previous is missing:sys.modules.pop(name,None)
                else:sys.modules[name]=previous
            _imp.release_lock()
        self.core = core
        self.service = service
        self.work = self.authority / "participant-snapshot"
        self.work.mkdir()
        self.native_temp = self.authority / "native-temporary"
        self.native_temp.mkdir()
        core.command = self._command
        core.prepare_native = self._prepare_native
        self.auth = service.Authority(self.root / "public", self.work, self.authority / "authority-state")

    async def initialize(self, env):
        return

    def _prepare_native(self, source, names=None):
        destination = Path(tempfile.mkdtemp(prefix="native-", dir=self.native_temp))
        destination.chmod(0o777)
        for name in self.core.REQUIRED if names is None else names:
            shutil.copyfile(Path(source) / name, destination / name)
            (destination / name).chmod(0o666)
        return destination

    def _command(self, arguments, cwd, log, *, native_timeout=110):
        import os
        import re
        import time
        from types import SimpleNamespace
        def bounded_run(argv, *, environment, cwd, stem, timeout, stdout_limit, stderr_limit, stdin_path=None):
            """No shell/retry; preserve bounded separate streams and first overflow chunk.

            The same complete function is embedded at source-preparation time into the
            private native method. There is no runtime monkeypatch or external import
            in a Task handler. FSIZE is a child-only extra bound, not a remote quota.
            """
            import hashlib
            import os
            from pathlib import Path
            import resource
            import selectors
            import stat
            import subprocess
            import time

            if not (isinstance(timeout, (int, float)) and timeout > 0 and
                    type(stdout_limit) is int and type(stderr_limit) is int and
                    0 < stdout_limit <= 32 * 1024**2 and 0 < stderr_limit <= 32 * 1024**2):
                raise ValueError('finite CLI timeout/stream bounds required')
            started = time.monotonic()
            deadline = started + timeout
            stem = Path(stem)
            limits = {'stdout': stdout_limit, 'stderr': stderr_limit}
            paths = {k: Path(str(stem) + '.' + k) for k in limits}
            streams = {}
            counts = {k: 0 for k in limits}
            overflow = {}
            failure = None
            child = None
            complete = False
            source = None
            stdin_binding = None
            selector = selectors.DefaultSelector()

            def child_limits():
                # No account/Python configuration changes; all limits apply only after
                # fork in our CLI child. Do not change the parent/Task native resources.
                _, hard = resource.getrlimit(resource.RLIMIT_FSIZE)
                bound = 64 * 1024**2
                if hard != resource.RLIM_INFINITY:
                    bound = min(bound, hard)
                resource.setrlimit(resource.RLIMIT_FSIZE, (bound, bound))
                resource.setrlimit(resource.RLIMIT_CORE, (0, 0))

            try:
                for name, path in paths.items():
                    fd = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW, 0o600)
                    streams[name] = os.fdopen(fd, 'wb', buffering=0)
                if stdin_path is not None:
                    path = Path(stdin_path)
                    info = path.lstat()
                    if not path.is_absolute() or '..' in path.parts or not stat.S_ISREG(info.st_mode) or info.st_nlink != 1 or info.st_size > 16384:
                        raise ValueError('only explicit ordinary <=16KiB trusted stdin file')
                    fd = os.open(path, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK)
                    source = os.fdopen(fd, 'rb')
                    actual = os.fstat(source.fileno())
                    version = lambda s: (s.st_dev,s.st_ino,s.st_size,s.st_mtime_ns,s.st_ctime_ns,s.st_mode,s.st_uid,s.st_gid,s.st_nlink)
                    if version(info) != version(actual):raise ValueError('stdin replaced before open')
                    raw = source.read(16385)
                    if len(raw) != info.st_size or version(info) != version(os.fstat(source.fileno())):raise ValueError('stdin changed')
                    source.seek(0)
                    stdin_binding = {'path':str(path),'bytes':len(raw),'sha256':hashlib.sha256(raw).hexdigest()}
                child = subprocess.Popen(list(argv), env=environment, cwd=cwd,
                    stdin=source if source is not None else subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                    close_fds=True, preexec_fn=child_limits)
                for name, pipe in (('stdout', child.stdout), ('stderr', child.stderr)):
                    os.set_blocking(pipe.fileno(), False)
                    selector.register(pipe, selectors.EVENT_READ, name)
                grace = min(.25, timeout / 10)
                while selector.get_map():
                    remaining = deadline - time.monotonic()
                    if remaining <= grace:
                        raise TimeoutError('local CLI observation deadline; remote state UNKNOWN')
                    for key, _ in selector.select(min(.05, remaining - grace)):
                        raw = os.read(key.fileobj.fileno(), 65536)
                        if not raw:
                            selector.unregister(key.fileobj)
                            continue
                        name = key.data
                        room = limits[name] - counts[name]
                        keep = raw[:room]
                        while keep:
                            written = streams[name].write(keep)
                            if not written:
                                raise OSError('short bounded stream write')
                            keep = keep[written:]
                        counts[name] += min(len(raw), room)
                        if len(raw) > room:
                            extra = Path(str(stem) + '.' + name + '.overflow')
                            fd = os.open(extra, os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW, 0o600)
                            with os.fdopen(fd, 'wb') as out:
                                out.write(raw[room:]); out.flush(); os.fsync(out.fileno())
                            overflow[name] = {'bytes': extra.stat().st_size,
                                'sha256': hashlib.sha256(extra.read_bytes()).hexdigest(), 'path': str(extra)}
                            raise ValueError('live ' + name + ' cap; remote state UNKNOWN')
                        if counts[name] >= limits[name]:
                            raise ValueError('live ' + name + ' cap reached exactly; remote state UNKNOWN')
                remaining = deadline - time.monotonic()
                if remaining <= 0:
                    raise TimeoutError('local CLI wait deadline; remote state UNKNOWN')
                child.wait(timeout=remaining)
                if source is not None and (version(info) != version(os.fstat(source.fileno())) or version(info) != version(path.lstat())):
                    raise ValueError('stdin changed during command')
                complete = True
            except BaseException as exc:
                failure = type(exc).__name__ + ': ' + str(exc)
                if child is not None and child.poll() is None:
                    child.kill()  # only this local CLI; remote still needs actual inspect
                    remaining = deadline - time.monotonic()
                    if remaining > 0:
                        try:
                            child.wait(timeout=min(.25, remaining))
                        except subprocess.TimeoutExpired:
                            pass
            finally:
                selector.close()
                if child is not None:
                    child.stdout.close(); child.stderr.close()
                if source is not None:source.close()
                for out in streams.values():
                    out.flush(); os.fsync(out.fileno()); out.close()
            files = {}
            for name, path in paths.items():
                if path.exists():
                    files[name] = {'path': str(path), 'bytes': path.stat().st_size,
                        'sha256': hashlib.sha256(path.read_bytes()).hexdigest()}
            return {'argv': list(argv), 'timeout_seconds': timeout,
                'started_mono': started, 'ended_mono': time.monotonic(),
                'local_returncode': None if child is None else child.returncode,
                'complete_cli_observation': complete and failure is None,
                'remote_state_unknown': child is not None and (not complete or failure is not None),
                'error': failure, 'files': files, 'overflow': overflow,
                'stdin_binding': stdin_binding,
                'stream_limits': limits, 'child_RLIMIT_FSIZE_bytes': 64 * 1024**2,
                'child_RLIMIT_CORE_bytes': 0,
                'local_process_closed': child is None or child.poll() is not None}
        cwd = Path(cwd).resolve()
        if self.native_temp.resolve() not in cwd.parents or native_timeout not in (110, 120):
            raise RuntimeError('Exact native staging and original per-role timeout required')
        name = 'sf08-native-' + uuid.uuid4().hex[:12]
        token = uuid.uuid4().hex
        command = ['docker', 'create', '--pull=never', '--name', name,
            '--label', 'cowork.native07='+token, '--network=none', '--cpus=1', '--memory=1g',
            '--memory-swap=1g', '--pids-limit=128', '--user', '65534:65534', '--read-only',
            '--cap-drop=ALL', '--security-opt=no-new-privileges:true',
            '--tmpfs', '/tmp:rw,nosuid,nodev,size=128m', '--workdir', str(cwd),
            '--env', 'PYTHONPATH=/usr/lib/freecad/lib', '--env', 'OMP_NUM_THREADS=1',
            '--env', 'OPENBLAS_NUM_THREADS=1', '--env', 'QT_QPA_PLATFORM=offscreen',
            '--env', 'HOME='+str(cwd),
            '--mount', f'type=bind,src={self.root},dst={self.root},readonly',
            '--mount', f'type=bind,src={cwd},dst={cwd}', '--entrypoint', arguments[0], IMAGE, *arguments[1:]]
        receipt = dict(schema='native07-exact-container-admission/v3-livebounds', name=name, token=token,
            expected_image=IMAGE, expected_user='65534:65534', create_argv=command,
            scientific_argv=list(arguments), native_timeout_seconds=native_timeout,
            purpose='private-native-witness-construction' if native_timeout == 120 else 'original-native-evaluation',
            started_unix_ns=time.time_ns(), cli_observations=[])
        receipt_path = self.authority/(name+'-admission.json')

        def persist(path, value):
            fd = os.open(path, os.O_WRONLY|os.O_CREAT|os.O_EXCL|os.O_NOFOLLOW, 0o600)
            with os.fdopen(fd, 'w') as out:
                json.dump(value, out, indent=2); out.write('\n'); out.flush(); os.fsync(out.fileno())

        def run_cli(argv, stage, seconds):
            stem = self.authority/(name+'-'+stage)
            observed = bounded_run(argv, environment=None, cwd=cwd, stem=stem,
                timeout=seconds, stdout_limit=8*1024**2, stderr_limit=8*1024**2)
            receipt['cli_observations'].append(observed)
            if not observed['complete_cli_observation'] or not observed['local_process_closed']:
                raise RuntimeError('Native CLI infrastructure observation incomplete; not proof of termination: '+str(observed['error']))
            return SimpleNamespace(returncode=observed['local_returncode'],
                stdout=Path(observed['files']['stdout']['path']).read_bytes().decode(errors='replace'),
                stderr=Path(observed['files']['stderr']['path']).read_bytes().decode(errors='replace'))

        def inspect(cid):
            result = run_cli(['docker','inspect',cid],'inspect-'+str(len(receipt['cli_observations'])),20)
            if result.returncode:
                raise RuntimeError('Cannot observe exact native CID: '+result.stderr[-1800:])
            rows=json.loads(result.stdout)
            if not isinstance(rows,list) or len(rows)!=1:
                raise RuntimeError('Invalid native inspection shape')
            row=rows[0];config=row.get('Config',{});host=row.get('HostConfig',{})
            if row.get('Id')!=cid or row.get('Image')!=IMAGE or config.get('User')!='65534:65534' or config.get('Labels',{}).get('cowork.native07')!=token:
                raise RuntimeError('Exact native CID/image/user/owner mismatch')
            expected={'NetworkMode':'none','ReadonlyRootfs':True,'Privileged':False,
                'NanoCpus':1000000000,'Memory':1073741824,'MemorySwap':1073741824,'PidsLimit':128}
            if any(host.get(k)!=v for k,v in expected.items()) or host.get('CapDrop')!=['ALL'] or host.get('CapAdd') or host.get('SecurityOpt')!=['no-new-privileges:true']:
                raise RuntimeError('Native actual resource/capability admission differs')
            mounts=row.get('Mounts',[])
            if len(mounts)!=2:
                raise RuntimeError('Exact two native bind mounts required')
            expected_mounts={str(self.root):False,str(cwd):True}
            for mount in mounts:
                target=mount.get('Destination');source=mount.get('Source')
                if target not in expected_mounts or source not in (target,'/host_mnt'+target) or mount.get('Type')!='bind' or mount.get('RW') is not expected_mounts[target] or mount.get('Propagation')!='rprivate':
                    raise RuntimeError('Native requested/actual exact mount differs')
            return row

        persist(receipt_path.with_suffix('.intent.json'),receipt)
        container=None
        try:
            created=run_cli(command,'create',30)
            receipt['create_result']=dict(returncode=created.returncode,stdout=created.stdout,stderr=created.stderr)
            if created.returncode:
                raise RuntimeError('Native Docker admission failed: '+created.stderr[-1800:])
            container=created.stdout.strip()
            if not re.fullmatch('[0-9a-f]{64}',container):
                container=None
                raise RuntimeError('Native create lacks full CID; never guess a cleanup target')
            receipt['container_id']=container
            receipt['admission']=inspect(container)
            if receipt['admission']['State']['Running'] or receipt['admission']['State']['Status']!='created':
                raise RuntimeError('New native container already started')
            receipt['start_argv']=['docker','start','--attach',container]
            process=run_cli(receipt['start_argv'],'attach',native_timeout)
            # Original API's log digest still refers to the actual stdout bytes;
            # complete stderr is separately bound in cli_observations, never merged.
            attach=receipt['cli_observations'][-1]
            shutil.copyfile(attach['files']['stdout']['path'],log)
            receipt['attach_exit_code']=process.returncode
            record=inspect(container);receipt['completion']=record;state=record['State']
            if state.get('Running') is not False or state.get('Status')!='exited' or state.get('Error') or type(state.get('ExitCode')) is not int:
                raise RuntimeError('Native execution has no completed actual terminal')
            if state.get('OOMKilled') is True:
                raise RuntimeError('Native resource exhaustion is infrastructure-invalid')
            code=state['ExitCode']
            if code==0 and process.returncode!=0:
                raise RuntimeError('Native attach lost despite successful child; no complete output')
            self.core.need(code==0,'native command failed: '+str(arguments[0])+': '+process.stdout[-1800:]+process.stderr[-1800:])
            return {'command':arguments,'exit_code':code,'log_sha256':self.core.sha(log)}
        except subprocess.TimeoutExpired as error:
            receipt['error']='Native transport observation timeout; not proof of termination'
            raise RuntimeError(receipt['error']) from error
        except BaseException as error:
            receipt['error']=type(error).__name__+': '+str(error)
            raise
        finally:
            if container:
                try:
                    row=inspect(container)
                    if row['State']['Running']:
                        stopped=run_cli(['docker','stop','--time','10',container],'normal-stop',20)
                        receipt['normal_stop']=dict(returncode=stopped.returncode,stdout=stopped.stdout,stderr=stopped.stderr)
                        row=inspect(container)
                        if stopped.returncode or row['State']['Running']:
                            raise RuntimeError('Exact own native helper did not stop normally')
                    removed=run_cli(['docker','rm',container],'normal-rm',15)
                    receipt['cleanup']=dict(returncode=removed.returncode,stdout=removed.stdout,stderr=removed.stderr)
                    if removed.returncode:
                        raise RuntimeError('Exact stopped native helper removal failed')
                except BaseException as error:
                    receipt['cleanup_error']=type(error).__name__+': '+str(error)
            receipt['ended_unix_ns']=time.time_ns()
            persist(receipt_path,receipt)

    async def _capture(self, env):
        capture = self.authority / ("capture-" + uuid.uuid4().hex)
        await env.snapshot_workspace(capture)
        shutil.rmtree(self.work)
        shutil.copytree(capture, self.work)
        return capture

    async def request(self, env, request):
        operation, arguments = request["op"], request["arguments"]
        allowed = {"state": set(), "geometry": set(), "baseline": set(), "incident": set(),
                   "release": {"epoch", "nonce", "x", "y"}, "verify": set()}
        if operation not in allowed or set(arguments) != allowed[operation]:
            raise ValueError("Unknown operation or incorrect exact argument fields")
        await self._capture(env)
        if operation == "state":
            result = self.auth.state_view()
        elif operation == "geometry":
            result = await asyncio.to_thread(self.auth.submit_geometry)
        elif operation in ("baseline", "incident"):
            result = await asyncio.to_thread(self.auth.run, operation)
        elif operation == "release":
            result = await asyncio.to_thread(self.auth.release, arguments)
        else:
            result = await asyncio.to_thread(self.auth.verify)
        await env.publish_tree(self.work)
        return {"accepted": True, **result}

    async def finalize(self, env):
        capture = await self._capture(env)
        if not self.auth.db["checkpoint"] or not self.auth.db["event"] or len(self.auth.db["runs"]) != 4:
            env.write_grade(score=0, workspace=capture, details={"reason": "Authoritative checkpoint/event/four native seeds incomplete"})
            return
        try:
            verdict = await asyncio.to_thread(self.auth.verify)
            env.write_grade(score=int(verdict["goal_satisfied"] is True), workspace=capture, details=verdict)
        except ValueError as error:
            env.write_grade(score=0, workspace=capture, details={"candidate_error": str(error)})

    async def reference_setup(self, env):
        """Same private witness and phase semantics; now uses recorded sandbox IO."""
        if self.auth.db['checkpoint'] is None:
            output=Path(tempfile.mkdtemp(prefix='reference-native-',dir=self.native_temp))
            output.chmod(0o777)
            args=['python3',str(self.root/'operator/witness.py'),'--public',str(self.root/'public'),
                  '--output',str(output/'baseline'),'--build-only']
            log=self.authority/('private-reference-'+uuid.uuid4().hex+'.log')
            await asyncio.to_thread(self._command,args,output,log,native_timeout=120)
            await env.publish_tree(output/'baseline','/workspace/candidate/baseline')
        else:
            await self._capture(env)
            challenge=self.auth.state_view()['challenge']
            self.auth.release({'epoch':challenge['epoch'],'nonce':challenge['nonce'],
                              'x':challenge['x']+20,'y':challenge['y']+20})
            spec=importlib.util.spec_from_file_location('sf08_author',self.root/'operator/witness.py')
            witness=importlib.util.module_from_spec(spec);spec.loader.exec_module(witness)
            incident=self.work/'candidate/incident';incident.mkdir()
            for name in ('alignment.FCStd','alignment.step','profile.csv'):
                shutil.copyfile(self.work/'candidate/baseline'/name,incident/name)
            witness.write_network(self.root/'public/assets',incident,True)
            await env.publish_tree(self.work)
