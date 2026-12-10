"""Explicit LibreOffice UNO calculateAll on a disposable workbook, with evidence.

Requires the distribution Python with python3-uno (default /usr/bin/python3).
Run inside the project's isolated, offline verifier container, never against a
user's live Office session. No macros, external refresh, or socket listener.
"""
from pathlib import Path
import argparse
import hashlib
import json
import os
import signal
import shutil
import subprocess
import sys
import tempfile
import time
import uuid


def recalculate(source, destination, logs, timeout=120, uno_python='/usr/bin/python3'):
    source = Path(source).resolve()
    destination = Path(destination).resolve()
    logs = Path(logs).resolve()
    if source == destination or destination.exists():
        raise ValueError('native recalculation requires a new disposable output')
    destination.parent.mkdir(parents=True, exist_ok=True)
    logs.mkdir(parents=True, exist_ok=True)
    cmd = [uno_python, str(Path(__file__).resolve()), '--worker', str(source), str(destination)]
    proc = subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                            text=True, start_new_session=True)
    timed_out = False
    try:
        stdout, stderr = proc.communicate(timeout=timeout)
    except subprocess.TimeoutExpired:
        timed_out = True
        os.killpg(proc.pid, signal.SIGKILL)
        stdout, stderr = proc.communicate()
    (logs/'stdout.log').write_text(stdout)
    (logs/'stderr.log').write_text(stderr)
    evidence = {'method': 'LibreOffice UNO calculateAll then storeAsURL',
                'source_sha256': hashlib.sha256(source.read_bytes()).hexdigest(),
                'source': str(source), 'destination': str(destination),
                'uno_python': uno_python, 'timeout_seconds': timeout,
                'timed_out': timed_out, 'returncode': proc.returncode,
                'output_exists': destination.is_file()}
    if destination.is_file():
        evidence['output_sha256'] = hashlib.sha256(destination.read_bytes()).hexdigest()
    parsed = []
    for line in stdout.splitlines():
        try:
            value = json.loads(line)
            if isinstance(value, dict) and value.get('calculate_all_called') is True:
                parsed.append(value)
        except ValueError:
            pass
    evidence['worker'] = parsed[0] if len(parsed) == 1 else None
    (logs/'execution.json').write_text(json.dumps(evidence, indent=2))
    if timed_out or proc.returncode or not destination.is_file() or len(parsed) != 1:
        raise RuntimeError('Explicit native recalculation failed; returncode='+str(proc.returncode)
            +'; timed_out='+str(timed_out)+'; see '+str(logs/'execution.json')
            +'; stdout_tail='+stdout[-3000:]+'; stderr_tail='+stderr[-6000:])
    return destination


def recalc(source, destination_dir):
    """Verifier-compatible API; native/runtime failures never become model failures."""
    source, destination_dir = Path(source), Path(destination_dir)
    try:
        return recalculate(source, destination_dir/source.name,
                           destination_dir/'native-logs'/source.stem)
    except OSError as exc:
        raise RuntimeError('Native engine I/O unavailable: '+str(exc)) from exc


def worker(source, destination):
    import uno
    from com.sun.star.beans import PropertyValue
    def prop(name, value):
        p = PropertyValue(); p.Name = name; p.Value = value; return p
    source, destination = Path(source).resolve(), Path(destination).resolve()
    with tempfile.TemporaryDirectory(prefix='cb-native-uno-') as temp:
        # Some Calc inputs fail type detection when loaded directly from a
        # read-only bind mount. A byte-identical private copy also ensures LO
        # never needs to create a lock beside the immutable submission.
        staged_source = Path(temp)/source.name
        shutil.copyfile(source, staged_source)
        source_hash = hashlib.sha256(source.read_bytes()).hexdigest()
        staged_hash = hashlib.sha256(staged_source.read_bytes()).hexdigest()
        if source_hash != staged_hash:
            raise RuntimeError('Native input staging changed workbook bytes')
        pipe = 'cb_'+uuid.uuid4().hex
        profile = Path(temp)/'profile'
        log = Path(temp)/'office.log'
        with log.open('w') as out:
            process = subprocess.Popen(['soffice', '-env:UserInstallation='+profile.as_uri(),
                '--headless', '--norestore', '--nodefault', '--nofirststartwizard',
                '--accept=pipe,name='+pipe+';urp;StarOffice.ServiceManager'], stdout=out, stderr=out)
            desktop = document = None
            try:
                local = uno.getComponentContext()
                resolver = local.ServiceManager.createInstanceWithContext('com.sun.star.bridge.UnoUrlResolver', local)
                deadline = time.monotonic()+25
                while True:
                    try:
                        context = resolver.resolve('uno:pipe,name='+pipe+';urp;StarOffice.ComponentContext')
                        break
                    except Exception:
                        if process.poll() is not None or time.monotonic() >= deadline:
                            raise RuntimeError('LibreOffice UNO pipe not ready')
                        time.sleep(.1)
                desktop = context.ServiceManager.createInstanceWithContext('com.sun.star.frame.Desktop', context)
                never = uno.getConstantByName('com.sun.star.document.MacroExecMode.NEVER_EXECUTE')
                no_update = uno.getConstantByName('com.sun.star.document.UpdateDocMode.NO_UPDATE')
                document = desktop.loadComponentFromURL(staged_source.as_uri(), '_blank', 0,
                    (prop('Hidden', True), prop('ReadOnly', False),
                     prop('MacroExecutionMode', never), prop('UpdateDocMode', no_update)))
                if document is None or not document.supportsService('com.sun.star.sheet.SpreadsheetDocument'):
                    raise RuntimeError('Input did not load as a spreadsheet')
                automatic_before = document.isAutomaticCalculationEnabled()
                document.enableAutomaticCalculation(True)
                document.calculateAll()
                document.storeAsURL(destination.as_uri(),
                    (prop('FilterName', 'Calc MS Excel 2007 XML'), prop('Overwrite', False)))
                print(json.dumps({'calculate_all_called': True,
                    'automatic_calculation_before': automatic_before,
                    'automatic_calculation_after': document.isAutomaticCalculationEnabled(),
                    'macros': 'NEVER_EXECUTE', 'external_updates': 'NO_UPDATE',
                    'staged_input_sha256': staged_hash, 'input_copy_byte_identical': True,
                    'connection': 'private_local_UNO_pipe',
                    'sheet_names': list(document.getSheets().getElementNames())}))
            finally:
                if document is not None:
                    try: document.close(True)
                    except Exception: pass
                if desktop is not None:
                    try: desktop.terminate()
                    except Exception: pass
                if process.poll() is None:
                    process.terminate()
                try: process.wait(timeout=10)
                except subprocess.TimeoutExpired:
                    process.kill(); process.wait()
                out.flush()
                sys.stderr.write(log.read_text())


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--worker', action='store_true')
    parser.add_argument('source')
    parser.add_argument('destination')
    parser.add_argument('--logs')
    args = parser.parse_args()
    if args.worker:
        worker(args.source, args.destination)
    else:
        if not args.logs: parser.error('--logs is required')
        recalculate(args.source, args.destination, args.logs)
