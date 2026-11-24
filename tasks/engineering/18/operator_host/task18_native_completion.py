"""Task18-only exact native lifecycle; derived from Task08's pinned journal.

No scientific predicate lives here. An attempted mutation is durable before
dispatch. Unknown/partial transport is retained and never retried or read back.
The only completed native returns consumed by the handler remain original 0/1.
"""
from datetime import datetime, timezone
import hashlib
import json
import math
import os
from pathlib import Path
import re
import selectors
import stat
import subprocess
import time
import uuid

IMAGE = 'sha256:489a153fd00b451f9487d5637fc93b85bdb1266c185ac67f864700ff18c4a7b5'
MAIN_IMAGE = 'sha256:489a153fd00b451f9487d5637fc93b85bdb1266c185ac67f864700ff18c4a7b5'
HEX = re.compile(r'[0-9a-f]{64}\Z')
LABEL = 'cowork.task18.final'
TAIL = ['/task/operator/evaluate.py', '--submission', '/workspace/output',
        '--authority', '/run/sealed/native-issuance.json', '--output',
        '/logs/verifier/native-result.json', '--scratch', '/tmp/native-regeneration']
STREAM_LIMIT = 2 * 1024**2  # Same finite attach bound as the Task08 donor.


class NativeInfrastructure(RuntimeError):
    pass


def require(ok, code):
    if not ok:
        raise NativeInfrastructure(code)


def digest(raw):
    return hashlib.sha256(raw).hexdigest()


def canonical(value):
    return (json.dumps(value, sort_keys=True, indent=2, allow_nan=False) + '\n').encode()


def strict_json(raw):
    def pairs(rows):
        out = {}
        for key, value in rows:
            require(key not in out, 'DUPLICATE_JSON_KEY')
            out[key] = value
        return out
    def finite(value):
        number = float(value)
        require(math.isfinite(number), 'NONFINITE_JSON')
        return number
    return json.loads(raw, object_pairs_hook=pairs, parse_float=finite,
        parse_constant=lambda _: (_ for _ in ()).throw(NativeInfrastructure('NONFINITE_JSON')))


def private_directory(path):
    path = Path(path)
    require(path.is_absolute() and '..' not in path.parts and str(path) == str(path.absolute()), 'PRIVATE_PATH')
    for parent in [*reversed(path.parents), path]:
        info = parent.lstat()
        require(stat.S_ISDIR(info.st_mode) and not stat.S_ISLNK(info.st_mode), 'LINKED_PRIVATE_PATH')
    info = path.lstat()
    require(info.st_uid == os.getuid() and stat.S_IMODE(info.st_mode) == 0o700, 'PRIVATE_OWNER_MODE')
    return path


def write_new(path, raw):
    fd = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW, 0o600)
    with os.fdopen(fd, 'wb') as stream:
        stream.write(raw)
        stream.flush()
        os.fsync(stream.fileno())


def durable(path, value):
    # Journal updates intentionally replace our own private regular file. No
    # consumer treats an intermediate update as a finalized qualification.
    stage = path.with_name('.' + path.name + '.' + uuid.uuid4().hex)
    write_new(stage, canonical(value))
    os.replace(stage, path)
    fd = os.open(path.parent, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW)
    try:
        os.fsync(fd)
    finally:
        os.close(fd)


def read_ordinary(path, maximum):
    fd = os.open(path, os.O_RDONLY | os.O_NOFOLLOW)
    with os.fdopen(fd, 'rb') as stream:
        before = os.fstat(stream.fileno())
        require(stat.S_ISREG(before.st_mode) and before.st_nlink == 1 and before.st_size <= maximum
                and before.st_uid == os.getuid(), 'ORDINARY_BOUNDED_FILE')
        raw = stream.read(maximum + 1)
        after = os.fstat(stream.fileno())
    require((before.st_dev, before.st_ino, before.st_size, before.st_mtime_ns, before.st_ctime_ns) ==
            (after.st_dev, after.st_ino, after.st_size, after.st_mtime_ns, after.st_ctime_ns)
            and len(raw) == before.st_size, 'FILE_CHANGED_DURING_READ')
    return raw


def bounded_cli(argv, timeout, limit):
    """Local Docker CLI only; a reaped CLI never proves remote termination."""
    end = time.monotonic() + timeout
    process = subprocess.Popen(argv, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                               stdin=subprocess.DEVNULL, close_fds=True)
    selector = selectors.DefaultSelector()
    output = [bytearray(), bytearray()]
    error = None
    reaped = False
    try:
        for index, pipe in enumerate((process.stdout, process.stderr)):
            os.set_blocking(pipe.fileno(), False)
            selector.register(pipe, selectors.EVENT_READ, index)
        while selector.get_map() or process.poll() is None:
            remaining = end - time.monotonic()
            if remaining <= 0:
                raise NativeInfrastructure('LOCAL_CLI_TIMEOUT_REMOTE_UNKNOWN')
            for key, _ in selector.select(min(.05, remaining)):
                block = os.read(key.fileobj.fileno(), 65536)
                if not block:
                    selector.unregister(key.fileobj)
                    key.fileobj.close()
                    continue
                available = limit - sum(map(len, output))
                output[key.data].extend(block[:available])
                if len(block) > available:
                    raise NativeInfrastructure('LOCAL_STREAM_CAP_PARTIAL_REMOTE_UNKNOWN')
        process.wait(timeout=max(.001, end - time.monotonic()))
        reaped = True
    except BaseException as exc:
        error = type(exc).__name__ + ': ' + str(exc)
    finally:
        selector.close()
        if process.poll() is None:
            process.kill()
        try:
            # Local child housekeeping cannot resume/retry remote native work.
            # Preserve unknown if even exact local CLI reaping is not provable.
            process.wait(timeout=15)
            reaped = True
        except subprocess.TimeoutExpired:
            error = (error or '') + '; LOCAL_CLI_REAP_UNPROVEN'
        for pipe in (process.stdout, process.stderr):
            if not pipe.closed:
                pipe.close()
    return dict(returncode=process.returncode, stdout=bytes(output[0]), stderr=bytes(output[1]),
                complete=error is None and reaped, error=error, local_client_reaped=reaped,
                local_client_pid=process.pid)


def parse_spec(argv, authority):
    require(type(argv) is list and argv[:2] == ['docker', 'run'] and argv.count(IMAGE) == 1,
            'FIXED_TASK18_RUN_REQUIRED')
    require(all(type(v) is str and '\0' not in v for v in argv), 'ARGV_STRING')
    split = argv.index(IMAGE)
    require(argv[split + 1:] == TAIL, 'SCIENTIFIC_ARGV_CHANGED')
    values, bare, mounts = {}, [], {}
    index = 2
    while index < split:
        token = argv[index]
        if token in ('--rm', '--read-only'):
            bare.append(token); index += 1; continue
        if '=' in token:
            key, value = token.split('=', 1); index += 1
        else:
            require(index + 1 < split, 'ARGUMENT_TRUNCATED')
            key, value = token, argv[index + 1]; index += 2
        if key == '--mount':
            pieces = value.split(',')
            fields = {}
            for piece in pieces:
                if '=' in piece:
                    name, entry = piece.split('=', 1)
                    require(name not in fields, 'DUPLICATE_MOUNT_KEY'); fields[name] = entry
            require(set(fields) == {'type', 'src', 'dst'} and fields['type'] == 'bind', 'FIXED_BIND_SCHEMA')
            ro = 'readonly' in pieces
            require(len(pieces) == 3 + int(ro), 'FIXED_BIND_OPTIONS')
            source, target = fields['src'], fields['dst']
            require(Path(source).is_absolute() and '..' not in Path(source).parts
                    and Path(source).is_relative_to(authority) and target not in mounts, 'SAME_AUTHORITY_BIND')
            require(str(Path(source)) == source, 'CANONICAL_BIND_SOURCE')
            mounts[target] = dict(Type='bind', Source=source, Destination=target,
                RW=not ro, Propagation='rprivate')
        else:
            values.setdefault(key, []).append(value)
    expected = {'--pull':['never'], '--network':['none'], '--cpus':['1'], '--memory':['1024m'],
        '--pids-limit':['256'], '--cap-drop':['ALL'], '--security-opt':['no-new-privileges'],
        '--user':['0:0'], '--entrypoint':['/usr/bin/python3'], '--workdir':['/tmp'],
        '--tmpfs':['/tmp:rw,nosuid,nodev,size=512m,mode=1777'],
        '--env':['HOME=/tmp', 'XDG_CONFIG_HOME=/tmp/.config', 'MPLCONFIGDIR=/tmp/mpl', 'PYTHONDONTWRITEBYTECODE=1']}
    require(values == expected and sorted(bare) == ['--read-only', '--rm'], 'FIXED_TASK18_PROFILE')
    require(set(mounts) == {'/workspace/output', '/task', '/run/sealed/native-issuance.json', '/logs/verifier'}
            and {target for target, row in mounts.items() if row['RW']} == {'/logs/verifier'}, 'FIXED_TASK18_MOUNT_SET')
    return split, mounts


def caps(values):
    require(values is None or type(values) is list, 'CAPABILITY_SCHEMA')
    out = []
    for value in values or []:
        require(type(value) is str, 'CAPABILITY_SCHEMA')
        normalized = value[4:] if value.startswith('CAP_') else value
        require(not normalized.startswith('CAP_'), 'MULTIPLE_CAP_PREFIX')
        out.append(normalized)
    require(len(set(out)) == len(out), 'DUPLICATE_CAPABILITY')
    return out


def verify_create_mounts(info, create_argv, *, nonce, name, mounts):
    """Join immutable create intent, Docker HostConfig and actual mounted access."""
    require(type(create_argv) is list and len(create_argv)>8 and create_argv[:7]==
        ['docker','create','--name',name,'--label',LABEL+'='+nonce,'--cidfile'], 'ACTUAL_CREATE_IDENTITY')
    cidfile=Path(create_argv[7])
    require(cidfile.is_absolute() and cidfile.name=='container.cid' and cidfile.parent.name=='task18-native-final-'+nonce,
        'ACTUAL_CREATE_CIDFILE')
    authority=cidfile.parent.parent
    _,declared=parse_spec(['docker','run','--rm',*create_argv[8:]],authority)
    require(declared==mounts,'ACTUAL_CREATE_MOUNT_INTENT')
    host=info.get('HostConfig',{})
    require(host.get('Binds') in (None,[]) and type(host.get('Mounts')) is list and len(host['Mounts'])==len(mounts),
        'ACTUAL_CREATE_HOST_MOUNTS')
    seen=set()
    for row in host['Mounts']:
        require(type(row) is dict and set(row)<= {'Type','Source','Target','ReadOnly','BindOptions'}
            and {'Type','Source','Target'}<=set(row),'ACTUAL_HOST_BIND_SCHEMA')
        target=row['Target'];require(target in mounts and target not in seen,'ACTUAL_HOST_BIND_TARGET');seen.add(target)
        wanted=mounts[target];readonly=row.get('ReadOnly',False)
        require(row['Type']=='bind' and row['Source']==wanted['Source'] and type(readonly) is bool
            and readonly is (not wanted['RW']),'ACTUAL_HOST_BIND_READONLY')
        options=row.get('BindOptions',{})
        require(type(options) is dict and set(options)<= {'Propagation'} and options.get('Propagation','rprivate')=='rprivate',
            'ACTUAL_HOST_BIND_PROPAGATION')
    return declared


def normalized_hostconfig(host):
    """Only explicit false/null represent the disabled OOM-kill override.

    Keep the original inspect bytes in the journal. Missing, true and non-bool
    values are invalid; every other HostConfig field remains type-exact.
    """
    require(type(host) is dict and 'OomKillDisable' in host
        and (host['OomKillDisable'] is False or host['OomKillDisable'] is None),
        'ACTUAL_OOM_KILL_DISABLE')
    return canonical(dict(host, OomKillDisable=False))


def verify(info, *, cid, nonce, name, mounts, create_argv):
    require(type(info) is dict and info.get('Id') == cid and info.get('Image') == IMAGE,
            'EXACT_CID_IMAGE')
    config = info.get('Config', {})
    require(info.get('Name') == '/' + name and config.get('User') == '0:0'
            and config.get('Labels', {}).get(LABEL) == nonce and config.get('Entrypoint') == ['/usr/bin/python3']
            and config.get('Cmd') == TAIL and config.get('WorkingDir') == '/tmp', 'EXACT_NATIVE_IDENTITY')
    host = info.get('HostConfig', {})
    normalized_hostconfig(host)
    require(all(host.get(key) == value for key, value in {'Memory':1073741824, 'NanoCpus':1000000000,
        'PidsLimit':256, 'NetworkMode':'none', 'ReadonlyRootfs':True, 'Privileged':False,
        'PidMode':'', 'IpcMode':'private'}.items())
        and caps(host.get('CapDrop')) == ['ALL'] and caps(host.get('CapAdd')) == []
        and host.get('SecurityOpt') in (['no-new-privileges'], ['no-new-privileges:true'])
        and host.get('AutoRemove') is False
        and host.get('Tmpfs') == {'/tmp':'rw,nosuid,nodev,size=512m,mode=1777'}, 'ACTUAL_HOSTCONFIG')
    env = config.get('Env')
    require(type(env) is list and all(env.count(value) == 1 for value in
        ('HOME=/tmp','XDG_CONFIG_HOME=/tmp/.config','MPLCONFIGDIR=/tmp/mpl','PYTHONDONTWRITEBYTECODE=1'))
        and all(sum(value.startswith(key + '=') for value in env) == 1 for key in
            ('HOME','XDG_CONFIG_HOME','MPLCONFIGDIR','PYTHONDONTWRITEBYTECODE')), 'ACTUAL_FIXED_ENVIRONMENT')
    verify_create_mounts(info, create_argv, nonce=nonce, name=name, mounts=mounts)
    rows = info.get('Mounts')
    require(type(rows) is list and len(rows) == len(mounts), 'ACTUAL_MOUNT_COUNT')
    seen = set()
    for row in rows:
        require(type(row) is dict and set(row) == {'Type','Source','Destination','Mode','RW','Propagation'}, 'ACTUAL_BIND_SHAPE')
        target = row['Destination']
        require(target in mounts and target not in seen, 'ACTUAL_BIND_DESTINATION'); seen.add(target)
        wanted = mounts[target]
        require(row['Type'] == 'bind' and type(row['RW']) is bool and row['RW'] == wanted['RW']
                and row['Propagation'] == 'rprivate' and row['Source'] in (wanted['Source'], '/host_mnt' + wanted['Source'])
                and type(row['Mode']) is str and row['Mode'] in (('', 'rw') if row['RW'] else ('', 'ro')), 'ACTUAL_BIND_PROFILE')
    return info


def terminal(state):
    require(type(state) is dict and state.get('Status') == 'exited' and state.get('Running') is False
        and all(state.get(key) is False for key in ('Paused','Restarting','Dead','OOMKilled'))
        and state.get('Error') == '' and type(state.get('ExitCode')) is int
        and 0 <= state['ExitCode'] <= 255, 'EXACT_TERMINAL_STATE')
    moments = []
    for key in ('StartedAt', 'FinishedAt'):
        value = state.get(key)
        require(type(value) is str, 'TERMINAL_CLOCK')
        parsed = datetime.fromisoformat(value.replace('Z', '+00:00'))
        require(parsed.tzinfo is not None and parsed.year > 1, 'TERMINAL_CLOCK')
        moments.append(parsed)
    require(moments[0] <= moments[1], 'TERMINAL_CLOCK_ORDER')
    return state['ExitCode']


def parent_reference(receipt_path, *, binding):
    """Bind the actual absolute journal to one canonical trial-relative locator.

    The parent hashes the real no-follow file. It never hashes a guessed
    relative cwd path, follows a symlink or publishes an outside-trial locator.
    """
    require(type(receipt_path) is str and type(binding) is dict
            and type(binding.get('trial_dir')) is str, 'PARENT_JOURNAL_ARGUMENT')
    path, trial = Path(receipt_path), Path(binding['trial_dir'])
    require(path.is_absolute() and trial.is_absolute() and '..' not in path.parts
            and '..' not in trial.parts and str(path) == receipt_path
            and str(trial) == binding['trial_dir'], 'PARENT_JOURNAL_CANONICAL_PATH')
    try:
        locator = path.relative_to(trial).as_posix()
    except ValueError as error:
        raise NativeInfrastructure('PARENT_JOURNAL_OUTSIDE_TRIAL') from error
    require(re.fullmatch(r'\.trusted-operator/task18-native-final-[0-9a-f]{32}/journal\.json', locator),
            'PARENT_JOURNAL_LOCATOR')
    private_directory(trial / '.trusted-operator')
    private_directory(path.parent)
    try:
        raw = read_ordinary(path, 4 * 1024**2)
    except OSError as error:
        raise NativeInfrastructure('PARENT_JOURNAL_NOFOLLOW_READ') from error
    value = strict_json(raw)
    nonce = value.get('nonce')
    require(value.get('schema') == 'task18-exact-final-native/v1'
        and value.get('original_binding') == binding and value.get('source_sha256') == digest(Path(__file__).read_bytes())
        and type(nonce) is str and re.fullmatch(r'[0-9a-f]{32}', nonce)
        and locator == '.trusted-operator/task18-native-final-' + nonce + '/journal.json'
        and value.get('name') == 'task18-final-' + nonce and HEX.fullmatch(str(value.get('container_id')))
        and value.get('closed') is True and value.get('disposition') == 'verified_native_exit'
        and value.get('native_terminal_verified') is True and value.get('attach_streams_complete') is True
        and type(value.get('native_exit_code')) is int and 0 <= value['native_exit_code'] <= 255,
        'PARENT_JOURNAL_COMPLETION_BINDING')
    return dict(receipt_path=locator, sha256=digest(raw), container_id=value['container_id'],
                name=value['name'], native_exit_code=value['native_exit_code'])


def run(argv, *, authority, binding, timeout=1800, cli=None, clock=None):
    """One final grader, never rerun; injectable CLI/clock are pure-test seams."""
    require(type(timeout) in (int, float) and 0 < timeout <= 1800, 'ORIGINAL_NATIVE_CEILING')
    cli, clock = cli or bounded_cli, clock or time.monotonic
    deadline = clock() + timeout
    authority = private_directory(authority)
    split, mounts = parse_spec(argv, authority)
    require(type(binding) is dict and set(binding) == {'container_id','nonce','handler_sha256','task_dir','trial_dir','session_id','image_id'}
        and HEX.fullmatch(str(binding.get('container_id')))
        and re.fullmatch(r'[0-9a-f]{32}', str(binding.get('nonce')))
        and binding.get('task_dir') == str(Path(__file__).resolve().parents[1])
        and binding.get('image_id') == MAIN_IMAGE
        and str(Path(binding.get('trial_dir', '')) / '.trusted-operator') == str(authority)
        and binding.get('session_id') == Path(binding['trial_dir']).name + '__env'
        and binding.get('handler_sha256') == digest(Path(__file__).with_name('handler.py').read_bytes()), 'ORIGINAL_AUTHORITY_BINDING')
    nonce = uuid.uuid4().hex
    name = 'task18-final-' + nonce
    root = authority / ('task18-native-final-' + nonce)
    reservation = dict(schema='task18-exclusive-final-reservation/v1', original_binding=binding,
        nonce=nonce, name=name, journal_directory=root.name, source_sha256=digest(Path(__file__).read_bytes()))
    reservation_raw = canonical(reservation)
    try:
        write_new(authority / 'task18-final-reservation.json', reservation_raw)
    except FileExistsError as error:
        raise NativeInfrastructure('FINAL_ALREADY_RESERVED_NO_NATIVE_RETRY') from error
    root.mkdir(mode=0o700)
    directory_fd = os.open(authority, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW)
    try:
        os.fsync(directory_fd)
    finally:
        os.close(directory_fd)
    path, cidfile = root / 'journal.json', root / 'container.cid'
    receipt = dict(schema='task18-exact-final-native/v1', donor='task08-exact-owned-native-completion/v2',
        original_binding=binding, source_sha256=digest(Path(__file__).read_bytes()),
        nonce=nonce, name=name, container_id=None, expected_image=IMAGE, expected_user='0:0',
        scientific_argv=TAIL, original_run_argv=argv, expected_mounts=mounts,
        reservation=dict(path='task18-final-reservation.json', bytes=len(reservation_raw), sha256=digest(reservation_raw)),
        timeout_ceiling_seconds=timeout, deadline_monotonic=deadline,
        no_native_retry=True, operations=[], disposition='planned', closed=False)
    durable(path, receipt)
    started, removed, cid = False, False, None

    def call(kind, command, *, mutation=False, cap=1024**2):
        intended = clock()
        remaining = deadline - intended
        operation = dict(sequence=len(receipt['operations']) + 1, kind=kind, argv=command,
            mutation=mutation, attempted=False, intended_at_utc=datetime.now(timezone.utc).isoformat(),
            intended_monotonic=intended, remaining_seconds=max(0, remaining))
        receipt['operations'].append(operation)
        if remaining <= 0:
            operation['error'] = 'ORIGINAL_DEADLINE_EXHAUSTED_NO_DISPATCH'; durable(path, receipt)
            raise NativeInfrastructure(operation['error'])
        operation['attempted'] = True
        durable(path, receipt)  # happens before every dispatch, including failed mutations
        try:
            dispatch_remaining = deadline - clock()
            require(dispatch_remaining > 0, 'ORIGINAL_DEADLINE_EXHAUSTED_BEFORE_DISPATCH')
            result = cli(command, min(20, dispatch_remaining) if kind != 'attach' else dispatch_remaining, cap)
        except BaseException as failure:
            operation.update(exception=type(failure).__name__ + ': ' + str(failure),
                returned_monotonic=clock(), local_client_reaped=None)
            durable(path, receipt)
            raise
        require(type(result) is dict and (type(result.get('returncode')) is int or result.get('returncode') is None)
            and type(result.get('stdout')) is bytes and type(result.get('stderr')) is bytes
            and type(result.get('complete')) is bool and type(result.get('local_client_reaped')) is bool,
            'LOCAL_CLI_RESULT_SCHEMA')
        refs = {}
        for stream in ('stdout', 'stderr'):
            raw = result[stream]
            require(len(raw) <= cap, 'LOCAL_CLI_RETURN_CAP')
            target = root / ('operation-%03d.%s' % (operation['sequence'], stream))
            write_new(target, raw)
            refs[stream] = dict(path=target.name, bytes=len(raw), sha256=digest(raw))
        operation.update(returncode=result['returncode'], complete=result['complete'], error=result.get('error'),
            streams=refs, returned_monotonic=clock(), local_client_reaped=result['local_client_reaped'],
            local_client_pid=result.get('local_client_pid'))
        durable(path, receipt)
        require(result['complete'] and result['local_client_reaped'] and not result.get('error')
                and sum(len(result[key]) for key in ('stdout', 'stderr')) <= cap and clock() < deadline,
                'LOCAL_CLI_INCOMPLETE_OR_DEADLINE_REMOTE_UNKNOWN')
        return result

    def inspect(kind):
        result = call(kind, ['docker', 'inspect', cid])
        require(result['returncode'] == 0, 'EXACT_INSPECT_TRANSPORT')
        values = strict_json(result['stdout'])
        require(type(values) is list and len(values) == 1, 'EXACT_ONE_INSPECT')
        value = verify(values[0], cid=cid, nonce=nonce, name=name, mounts=mounts, create_argv=create)
        receipt[kind] = value
        durable(path, receipt)
        return value

    try:
        image = call('image', ['docker', 'image', 'inspect', IMAGE])
        require(image['returncode'] == 0, 'IMAGE_ADMISSION_TRANSPORT')
        images = strict_json(image['stdout'])
        require(type(images) is list and len(images) == 1 and images[0].get('Id') == IMAGE
                and images[0].get('Os') == 'linux' and images[0].get('Architecture') == 'arm64'
                and images[0].get('Config', {}).get('Volumes') in (None, {}), 'IMAGE_PLATFORM_OR_ANONYMOUS_VOLUME')
        receipt['image_inspect'] = images[0]
        head = [value for value in argv[2:split] if value != '--rm']
        create = ['docker', 'create', '--name', name, '--label', LABEL + '=' + nonce,
                  '--cidfile', str(cidfile), *head, IMAGE, *TAIL]
        result = call('create', create, mutation=True)
        require(result['returncode'] == 0, 'CREATE_TRANSPORT_UNKNOWN')
        returned = result['stdout'].strip().decode('ascii')
        cidbytes = read_ordinary(cidfile, 65)
        require(HEX.fullmatch(returned) and cidbytes.strip() == returned.encode(), 'CREATE_CIDFILE_IDENTITY')
        receipt['cidfile'] = dict(path=cidfile.name, bytes=len(cidbytes), sha256=digest(cidbytes))
        cid = returned; receipt['container_id'] = cid; durable(path, receipt)
        before = inspect('inspect_before_start')
        require(before['State'].get('Status') == 'created' and before['State'].get('Running') is False
                and before['State'].get('Error') == '', 'NOT_FRESH_CREATED')
        started = True
        result = call('attach', ['docker', 'start', '--attach', cid], mutation=True, cap=STREAM_LIMIT)
        after = inspect('inspect_after_exit')
        require(normalized_hostconfig(before['HostConfig']) == normalized_hostconfig(after['HostConfig']), 'ACTUAL_HOSTCONFIG_CHANGED')
        native = terminal(after['State'])
        require(result['returncode'] == native, 'ATTACH_NATIVE_EXIT_MISMATCH')
        receipt.update(native_exit_code=native, native_terminal_verified=True, attach_streams_complete=True)
        cleanup = inspect('inspect_before_cleanup')
        require(normalized_hostconfig(before['HostConfig']) == normalized_hostconfig(cleanup['HostConfig']), 'ACTUAL_HOSTCONFIG_CHANGED')
        require(terminal(cleanup['State']) == native, 'TERMINAL_CHANGED_BEFORE_CLEANUP')
        removal = call('remove', ['docker', 'rm', cid], mutation=True)
        removed = removal['returncode'] == 0
        receipt['remove_returned_zero'] = removed
        durable(path, receipt)
        require(removed, 'REMOVE_TRANSPORT_UNKNOWN')
        for kind, selector in (('absence_cid', 'id=' + cid), ('absence_name', 'name=^/' + name + '$')):
            absent = call(kind, ['docker','container','ls','--all','--no-trunc','--filter',selector,'--format','{{.ID}}'])
            require(absent['returncode'] == 0 and absent['stdout'].strip() == b'', 'ABSENCE_UNKNOWN_OR_NONEMPTY')
        receipt.update(disposition='verified_native_exit', closed=True)
        durable(path, receipt)
        completed = subprocess.CompletedProcess(argv, native, result['stdout'].decode(errors='replace'), result['stderr'].decode(errors='replace'))
        completed.native_execution_receipt = str(path)
        completed.native_execution_record = receipt
        return completed
    except BaseException as error:
        receipt.update(disposition='infrastructure', error=type(error).__name__ + ': ' + str(error),
            native_started_attempted=any(op['kind'] == 'attach' and op['attempted'] for op in receipt['operations']), remove_returned_zero=removed,
            no_mutation_retry=True, remote_unknown_or_evidence_incomplete=True)
        # An unknown create/start/remove is NEVER followed by another mutation.
        # Preserve an actual cidfile if Docker wrote one; it is an observation,
        # not authorization to repeat the action or remove a guessed identity.
        if cid is None and cidfile.exists():
            try:
                observed = read_ordinary(cidfile, 65).strip().decode('ascii')
                require(HEX.fullmatch(observed), 'PARTIAL_CIDFILE_INVALID')
                receipt['observed_unverified_cidfile'] = observed
            except BaseException as read_error:
                receipt['cidfile_read_error'] = type(read_error).__name__ + ': ' + str(read_error)
        durable(path, receipt)
        raise NativeInfrastructure('Task18 final native invalid; retained journal: ' + str(path)) from error


def validate_completed_receipt(receipt, *, receipt_path, read_trial, expected_binding,
                               expected_run_argv, expected_source_sha256, expected_receipt_sha256):
    """Independent readonly consumer for a future central adapter revision.

    read_trial supplies authenticated stable bytes relative to one trial root.
    This function never observes Docker, writes an artifact or returns a score.
    Old anonymous Task18 receipts cannot satisfy this new contract.
    """
    require(type(receipt_path) is str and re.fullmatch(
        r'\.trusted-operator/task18-native-final-[0-9a-f]{32}/journal\.json', receipt_path), 'FINAL_JOURNAL_PATH_SCHEMA')
    require(HEX.fullmatch(str(expected_source_sha256)) and HEX.fullmatch(str(expected_receipt_sha256)), 'FINAL_PARENT_HASH_SCHEMA')
    journal_raw = read_trial(receipt_path)
    require(type(journal_raw) is bytes and len(journal_raw) <= 4 * 1024**2
        and digest(journal_raw) == expected_receipt_sha256 and strict_json(journal_raw) == receipt,
        'FINAL_JOURNAL_BYTES_OR_PARENT_BINDING')
    required = {'schema','donor','original_binding','source_sha256','nonce','name','container_id',
        'expected_image','expected_user','scientific_argv','original_run_argv','expected_mounts',
        'timeout_ceiling_seconds','deadline_monotonic','no_native_retry','operations','disposition','closed',
        'image_inspect','cidfile','reservation','inspect_before_start','inspect_after_exit','inspect_before_cleanup',
        'native_exit_code','native_terminal_verified','attach_streams_complete','remove_returned_zero'}
    require(type(receipt) is dict and set(receipt) == required
        and receipt['schema'] == 'task18-exact-final-native/v1' and receipt['disposition'] == 'verified_native_exit'
        and all(receipt[k] is True for k in ('closed','no_native_retry','native_terminal_verified',
            'attach_streams_complete','remove_returned_zero')), 'FINAL_RECEIPT_NOT_COMPLETE')
    nonce, cid, name = receipt['nonce'], receipt['container_id'], receipt['name']
    require(type(nonce) is str and re.fullmatch(r'[0-9a-f]{32}', nonce) and HEX.fullmatch(str(cid))
        and name == 'task18-final-' + nonce and receipt['expected_image'] == IMAGE
        and receipt['expected_user'] == '0:0' and receipt['scientific_argv'] == TAIL
        and receipt['original_binding'] == expected_binding and receipt['source_sha256'] == expected_source_sha256
        and receipt['original_run_argv'] == expected_run_argv, 'FINAL_RECEIPT_BINDING')
    base = '.trusted-operator/task18-native-final-' + nonce
    require(receipt_path == base + '/journal.json', 'FINAL_JOURNAL_LOCATOR')
    authority = Path(expected_binding['trial_dir']) / '.trusted-operator'
    split, mounts = parse_spec(expected_run_argv, authority)
    require(receipt['expected_mounts'] == mounts, 'FINAL_EXPECTED_MOUNTS')
    deadline, ceiling = receipt['deadline_monotonic'], receipt['timeout_ceiling_seconds']
    require(type(deadline) in (int,float) and math.isfinite(deadline)
        and type(ceiling) in (int,float) and math.isfinite(ceiling) and 0 < ceiling <= 1800, 'FINAL_DEADLINE_SCHEMA')
    paths = [receipt_path]
    reservation_path = '.trusted-operator/task18-final-reservation.json'
    reservation_raw = read_trial(reservation_path)
    reservation = strict_json(reservation_raw)
    require(receipt['reservation'] == dict(path='task18-final-reservation.json', bytes=len(reservation_raw), sha256=digest(reservation_raw))
        and reservation == dict(schema='task18-exclusive-final-reservation/v1', original_binding=expected_binding,
            nonce=nonce, name=name, journal_directory='task18-native-final-' + nonce, source_sha256=expected_source_sha256),
        'FINAL_EXCLUSIVE_RESERVATION')
    paths.append(reservation_path)
    def reference(ref, maximum):
        require(type(ref) is dict and set(ref) == {'path','bytes','sha256'}
            and type(ref['path']) is str and re.fullmatch(r'[A-Za-z0-9_.-]+', ref['path'])
            and ref['path'] not in ('.','..') and type(ref['bytes']) is int and 0 <= ref['bytes'] <= maximum
            and HEX.fullmatch(str(ref['sha256'])), 'FINAL_STREAM_REFERENCE')
        path = base + '/' + ref['path']; raw = read_trial(path)
        require(type(raw) is bytes and len(raw) == ref['bytes'] and digest(raw) == ref['sha256'], 'FINAL_STREAM_BYTES')
        paths.append(path)
        return raw
    cidraw = reference(receipt['cidfile'], 65)
    require(receipt['cidfile']['path'] == 'container.cid' and cidraw.strip() == cid.encode(), 'FINAL_CIDFILE')
    head = [v for v in expected_run_argv[2:split] if v != '--rm']
    expected_commands = [
        ('image', ['docker','image','inspect',IMAGE], False),
        ('create', ['docker','create','--name',name,'--label',LABEL+'='+nonce,'--cidfile',
            str(authority / ('task18-native-final-' + nonce) / 'container.cid'), *head, IMAGE, *TAIL], True),
        ('inspect_before_start', ['docker','inspect',cid], False),
        ('attach', ['docker','start','--attach',cid], True),
        ('inspect_after_exit', ['docker','inspect',cid], False),
        ('inspect_before_cleanup', ['docker','inspect',cid], False),
        ('remove', ['docker','rm',cid], True),
        ('absence_cid', ['docker','container','ls','--all','--no-trunc','--filter','id='+cid,'--format','{{.ID}}'], False),
        ('absence_name', ['docker','container','ls','--all','--no-trunc','--filter','name=^/'+name+'$','--format','{{.ID}}'], False)]
    operations = receipt['operations']
    require(type(operations) is list and len(operations) == len(expected_commands), 'FINAL_OPERATION_SET')
    previous_return = None
    native = receipt['native_exit_code']
    require(type(native) is int and 0 <= native <= 255, 'FINAL_NATIVE_RC')
    for index, (operation, (kind, command, mutation)) in enumerate(zip(operations, expected_commands), 1):
        require(type(operation) is dict and operation.get('sequence') == index
            and operation.get('kind') == kind and operation.get('argv') == command
            and operation.get('mutation') is mutation and operation.get('attempted') is True
            and operation.get('complete') is True and operation.get('local_client_reaped') is True
            and operation.get('error') is None and 'exception' not in operation
            and type(operation.get('returncode')) is int
            and operation['returncode'] == (native if kind == 'attach' else 0), 'FINAL_OPERATION_CONTRACT')
        start, returned, remaining = (operation.get(k) for k in ('intended_monotonic','returned_monotonic','remaining_seconds'))
        require(all(type(v) in (int,float) and math.isfinite(v) for v in (start,returned,remaining))
            and start <= returned < deadline and (previous_return is None or previous_return <= start)
            and 0 < remaining <= ceiling and remaining == deadline - start, 'FINAL_OPERATION_CLOCK')
        previous_return = returned
        require(set(operation['streams']) == {'stdout','stderr'}, 'FINAL_STREAM_SET')
        require(all(operation['streams'][stream].get('path') == 'operation-%03d.%s' % (index,stream)
                    for stream in ('stdout','stderr')), 'FINAL_EXACT_STREAM_LOCATOR')
        out, err = (reference(operation['streams'][stream], STREAM_LIMIT if kind == 'attach' else 1024**2)
                    for stream in ('stdout','stderr'))
        require(len(out) + len(err) <= (STREAM_LIMIT if kind == 'attach' else 1024**2), 'FINAL_TOTAL_STREAM_BOUND')
        if kind == 'image':
            images = strict_json(out)
            require(type(images) is list and len(images) == 1 and images[0] == receipt['image_inspect']
                and images[0].get('Id') == IMAGE and images[0].get('Os') == 'linux'
                and images[0].get('Architecture') == 'arm64'
                and images[0].get('Config',{}).get('Volumes') in (None,{}), 'FINAL_IMAGE_ADMISSION')
        elif kind == 'create': require(out.strip() == cid.encode(), 'FINAL_CREATE_CID')
        elif kind.startswith('inspect_'):
            rows = strict_json(out)
            require(type(rows) is list and len(rows) == 1 and rows[0] == receipt[kind], 'FINAL_ACTUAL_INSPECT_BYTES')
            info = verify(rows[0], cid=cid, nonce=nonce, name=name, mounts=mounts, create_argv=expected_commands[1][1])
            if kind == 'inspect_before_start':
                require(info['State'].get('Status') == 'created' and info['State'].get('Running') is False
                    and info['State'].get('Error') == '', 'FINAL_FRESH_CREATED')
            else:
                require(terminal(info['State']) == native and normalized_hostconfig(info['HostConfig']) == normalized_hostconfig(receipt['inspect_before_start']['HostConfig']), 'FINAL_NATIVE_TERMINAL')
        elif kind.startswith('absence_'): require(out.strip() == b'', 'FINAL_CURRENT_ABSENCE_NONEMPTY')
    return dict(schema='task18-readonly-completion-validation/v1', container_id=cid, name=name,
        image_id=IMAGE, native_exit_code=native, native_terminal_verified=True,
        original_cleanup_verified=True, evidence_paths=sorted(set(paths)), no_scientific_score=True)
