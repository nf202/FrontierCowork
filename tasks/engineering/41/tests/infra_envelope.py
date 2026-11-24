#!/usr/bin/env python3
"""Task-local I/O boundary around the byte-preserved scientific verifier.

Only real OS/SQLite resource exceptions are promoted. Candidate parse/contract
failures retain the original verdict; the original report and reward are kept
under original-grader/ before publishing the transport result.
"""
import argparse
import contextlib
import errno
import functools
import hashlib
import importlib.util
import io
import json
import os
from pathlib import Path
import shutil
import sqlite3
import sys
import tempfile
from types import SimpleNamespace


SCIENCE = Path(__file__).with_name('verify.py')
RESOURCE_ERRNOS = {errno.ENOSPC, errno.EDQUOT, errno.EIO, errno.ENOMEM,
                   errno.EMFILE, errno.ENFILE, errno.ENODEV, errno.ESTALE}
SQLITE_RESOURCE_CODES = {sqlite3.SQLITE_IOERR, sqlite3.SQLITE_FULL,
                         sqlite3.SQLITE_NOMEM}


def load_science():
    spec = importlib.util.spec_from_file_location('commissioning41_science', SCIENCE)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def exception_chain(error):
    seen = set()
    while error is not None and id(error) not in seen:
        seen.add(id(error))
        yield error
        error = error.__cause__ or error.__context__


class Boundary:
    def __init__(self, science, args):
        self.science = science
        self.trusted_roots = [args.inputs, args.seal, args.bulletin,
                              SCIENCE.parent, args.log_dir]
        self.faults = []

    def trusted_path(self, value):
        if value is None or not isinstance(value, (str, bytes, os.PathLike)):
            return False
        path = Path(os.fsdecode(value)).absolute()
        return any(path == root.absolute() or root.absolute() in path.parents
                   for root in self.trusted_roots)

    def promote(self, error, stage, trusted=False, path=None):
        for cause in exception_chain(error):
            is_os = isinstance(cause, OSError)
            sql_code = getattr(cause, 'sqlite_errorcode', None)
            is_sql_resource = (isinstance(cause, sqlite3.Error)
                               and isinstance(sql_code, int)
                               and sql_code & 255 in SQLITE_RESOURCE_CODES)
            if not (is_os or is_sql_resource):
                continue
            trusted_source = (trusted or self.trusted_path(path)
                              or self.trusted_path(getattr(cause, 'filename', None))
                              or self.trusted_path(getattr(cause, 'filename2', None)))
            if not (trusted_source or is_sql_resource
                    or cause.errno in RESOURCE_ERRNOS):
                continue
            fault = {'stage': stage, 'exception_type': type(cause).__name__,
                     'errno': getattr(cause, 'errno', None),
                     'sqlite_errorcode': sql_code,
                     'filename': os.fsdecode(cause.filename) if is_os and cause.filename is not None else None,
                     'filename2': os.fsdecode(cause.filename2) if is_os and cause.filename2 is not None else None,
                     'trusted_source': trusted_source}
            self.faults.append(fault)
            raise self.science.Infrastructure(
                f'trusted I/O unavailable at {stage}: {type(cause).__name__}: {cause}') from cause

    def guard(self, name, trusted=False, path_arg=False):
        original = getattr(self.science, name)

        @functools.wraps(original)
        def guarded(*args, **kwargs):
            try:
                return original(*args, **kwargs)
            except (OSError, self.science.Reject, self.science.Infrastructure) as error:
                self.promote(error, name, trusted, args[0] if path_arg and args else None)
                raise
        setattr(self.science, name, guarded)

    def install(self):
        # Every native_run path is operator-owned staging, executable or output.
        for name in ('native_run', 'verify_inputs'):
            self.guard(name, trusted=True)
        for name in ('load_json', 'read_csv', 'sha', 'extract_native'):
            self.guard(name, path_arg=True)
        self.guard('verify')
        boundary = self
        original_temporary = tempfile.TemporaryDirectory

        @contextlib.contextmanager
        def trusted_temporary(*args, **kwargs):
            try:
                manager = original_temporary(*args, **kwargs)
                path = manager.__enter__()
            except OSError as error:
                boundary.promote(error, 'trusted_temporary_directory', trusted=True)
                raise
            boundary.trusted_roots.append(Path(path))
            try:
                yield path
            finally:
                # Do not catch exceptions thrown through yield: candidate I/O
                # is classified by its source, independently of scratch cleanup.
                try:
                    manager.__exit__(None, None, None)
                except OSError as error:
                    boundary.promote(error, 'trusted_temporary_cleanup', trusted=True)
                    raise

        # Do not change the process-global tempfile module used by other code.
        self.science.tempfile = SimpleNamespace(TemporaryDirectory=trusted_temporary)


def parser():
    value = argparse.ArgumentParser(description=__doc__)
    value.add_argument('--output', type=Path, default=Path('/workspace/output'))
    value.add_argument('--inputs', type=Path, default=Path('/workspace/inputs'))
    value.add_argument('--seal', type=Path, default=Path('/seals/baseline.json'))
    value.add_argument('--bulletin', type=Path, default=Path('/opt/task/bulletin.jsonl'))
    value.add_argument('--log-dir', type=Path, default=Path('/logs/verifier'))
    return value


def run(argv=None):
    args = parser().parse_args(argv)
    science = load_science()
    boundary = Boundary(science, args)
    boundary.install()
    logs = args.log_dir
    original_logs = logs / 'original-grader'
    stdout, stderr = io.StringIO(), io.StringIO()
    original_argv = sys.argv
    failure = None
    code = 125
    try:
        logs.mkdir(parents=True, exist_ok=True)
        for name in ('reward.txt', 'reward.json', 'result.json', 'boundary_error.json', 'detail.json'):
            (logs / name).unlink(missing_ok=True)
        original_logs.mkdir(exist_ok=False)
        sys.argv = [str(SCIENCE), '--output', str(args.output), '--inputs', str(args.inputs),
                    '--seal', str(args.seal), '--bulletin', str(args.bulletin),
                    '--log-dir', str(original_logs)]
        with contextlib.redirect_stdout(stdout), contextlib.redirect_stderr(stderr):
            code = science.main()
    except (OSError, science.Infrastructure) as error:
        # This try contains only envelope/log operations and guarded main. The
        # original main already handles candidate OSError inside verify().
        failure = error
        if isinstance(error, OSError):
            try:
                boundary.promote(error, 'trusted_grader_logs', trusted=True)
            except science.Infrastructure as promoted:
                failure = promoted
    finally:
        sys.argv = original_argv
    sys.stdout.write(stdout.getvalue())
    sys.stderr.write(stderr.getvalue())
    try:
        if original_logs.is_dir():
            (original_logs / 'stdout.txt').write_text(stdout.getvalue())
            (original_logs / 'stderr.txt').write_text(stderr.getvalue())
        detail_path = original_logs / 'detail.json'
        detail = json.loads(detail_path.read_text()) if detail_path.is_file() else None
        infrastructure = failure is not None or code == 125 or bool(boundary.faults)
        raw_reward = original_logs / 'reward.txt'
        original_files = {path.name: hashlib.sha256(path.read_bytes()).hexdigest()
                          for path in original_logs.iterdir() if path.is_file()}
        result = {'schema': 'commissioning41-io-envelope/v1',
                  'evaluation_status': 'infrastructure_error' if infrastructure else 'scored',
                  'score': None if infrastructure else int(raw_reward.read_text().strip()),
                  'model_score_claim': not infrastructure,
                  'original_verifier_sha256': hashlib.sha256(SCIENCE.read_bytes()).hexdigest(),
                  'envelope_sha256': hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
                  'original_returncode': code, 'original_files': original_files,
                  'original_detail': detail, 'os_faults': boundary.faults}
        if infrastructure:
            result['infrastructure_error'] = str(failure or (detail or {}).get('error') or 'trusted I/O failure')
            (logs / 'boundary_error.json').write_text(json.dumps(result, indent=2) + '\n')
        elif raw_reward.is_file():
            shutil.copyfile(raw_reward, logs / 'reward.txt')
        if detail_path.is_file():
            shutil.copyfile(detail_path, logs / 'detail.json')
        (logs / 'result.json').write_text(json.dumps(result, indent=2) + '\n')
        return 125 if infrastructure else code
    except OSError as error:
        # A broken log destination may be unable to hold a receipt. Stdout and
        # exit 125 remain explicit; no canonical reward is published beforehand
        # when original execution is invalid.
        try:
            (logs / 'reward.txt').unlink(missing_ok=True)
        except OSError:
            pass
        print(json.dumps({'evaluation_status': 'infrastructure_error', 'score': None,
                          'infrastructure_error': str(error),
                          'errno': error.errno, 'model_score_claim': False}))
        return 125


if __name__ == '__main__':
    raise SystemExit(run())
