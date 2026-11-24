"""Daemon evidence, never attach-CLI inference, owns native lifecycle truth."""


def owned(info, cid, image, nonce):
    try:
        if (info["Id"] != cid or info["Image"] != image
                or info["Config"]["Labels"].get("cowork.task33.nonce") != nonce
                or info["HostConfig"]["NetworkMode"] != "none"):
            raise RuntimeError("Native child identity/image/nonce/offline mismatch")
        state = info["State"]
        if not isinstance(state, dict) or type(state.get("Running")) is not bool:
            raise RuntimeError("Native daemon state missing or malformed")
    except (KeyError, TypeError, AttributeError) as error:
        raise RuntimeError("Malformed native daemon inspection") from error
    return info


def exited(info, allowed=(0, 125)):
    state = info["State"]
    if (state.get("Status") != "exited" or state.get("Running") is not False
            or state.get("Paused") is not False or state.get("Restarting") is not False
            or state.get("Dead") is not False or state.get("OOMKilled") is not False
            or state.get("Error") != "" or type(state.get("ExitCode")) is not int
            or state["ExitCode"] not in allowed):
        raise RuntimeError("Native child did not reach a clean daemon-confirmed exited state")
    return info


def stopped_for_cleanup(info):
    state = info["State"]
    if state.get("Running") is not False or state.get("Status") not in ("exited", "created", "dead"):
        raise RuntimeError("Exact native CID has not been confirmed stopped for cleanup")
    return info


def confirm_absent(cid, inspect_result, listing_result):
    # A daemon outage/permission error is never evidence of deletion. Require
    # both an exact no-such-object response and a successful empty ID listing.
    diagnostic = (inspect_result.stderr or "").strip()
    permitted = {"Error: No such object: " + cid, "error: no such object: " + cid,
                 "Error response from daemon: No such container: " + cid}
    if (inspect_result.returncode != 1 or diagnostic not in permitted
            or listing_result.returncode != 0 or listing_result.stdout.strip()):
        raise RuntimeError("Exact CID deletion is unconfirmed; daemon error is not absence")
    return True
