"""Operator-owned native-child watchdog, not a candidate-command executor."""
import time
from native_state import exited

HOST_RESERVE_BYTES = 2 * 1024**3
DISK_HEADROOM_BYTES = 256 * 1024**2


def wait_bounded(process, free_bytes, abort_owned, inspect_owned, *, timeout=600,
                 clock=time.monotonic, sleep=time.sleep):
    started = clock()
    reason = None
    terminal = None
    while True:
        info = inspect_owned()  # Failed daemon inspection is infrastructure.
        state = info["State"]
        attach_code = process.poll()
        if state.get("Status") == "exited":
            terminal = exited(info)
            break
        if attach_code is not None:
            reason = "Attach CLI ended before a daemon-confirmed native exit"
            break
        if free_bytes() < HOST_RESERVE_BYTES + DISK_HEADROOM_BYTES:
            reason = "Operator disk guard reached; no scientific score"
            break
        if clock() - started >= timeout:
            reason = "Bounded native scientific worker timed out"
            break
        sleep(.1)
    if reason is not None:
        # abort_owned must validate the exact CID/image/nonce first. It may
        # never act on an arbitrary candidate name or a broad Docker selector.
        abort_owned()
        try:
            process.wait(timeout=10)
        except Exception:
            process.kill()
            process.wait(timeout=5)
        raise RuntimeError(reason)
    # Even a clean daemon result cannot conceal a failed attach/transport. Its
    # return code does not supply the native ExitCode; the daemon already did.
    try:
        attach_code = process.wait(timeout=10)
    except Exception as error:
        abort_owned()
        raise RuntimeError("Native attach transport did not close") from error
    if attach_code != terminal["State"]["ExitCode"]:
        raise RuntimeError("Native attach transport differs from daemon ExitCode")
    return terminal
