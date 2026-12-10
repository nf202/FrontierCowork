"""Inactive task33-local provider; frozen P1 implementations are not modified."""
import asyncio
from pathlib import Path, PurePosixPath
import shutil
import tarfile
import tempfile
import time

from remaining_bridge import HostOperatorDockerEnvironment, CandidateSubmissionError
from limits import COMMAND_SECONDS, EPISODE_SECONDS, MAX_ARCHIVE_BYTES, command_timeout, copy_bounded, manifest, validate_tar_members

HOST_RESERVE_BYTES = 2 * 1024**3


class Task33ReviewEnvironment(HostOperatorDockerEnvironment):
    async def exec(self, command, cwd=None, env=None, timeout_sec=None, user=None):
        active = (not getattr(self, "_bridge_busy", True)
                  and not getattr(self, "_bridge_finalized", False)
                  and "__verifier__" not in self.session_id)
        if active:
            remaining = self.handler.deadline - time.monotonic()
            if remaining <= 0:
                self.handler.budget_exhausted = True
                raise ValueError("The same7200s episode budget is exhausted")
            timeout_sec = command_timeout(self.handler.deadline, timeout_sec)
            # A model's terminal/tool request can never select a trusted UID.
            user = f"{self.candidate_uid}:{self.candidate_gid}"
        return await super().exec(command, cwd=cwd, env=env, timeout_sec=timeout_sec, user=user)

    async def snapshot_workspace(self, destination, max_bytes=MAX_ARCHIVE_BYTES, source="/workspace"):
        if max_bytes != MAX_ARCHIVE_BYTES or source != "/workspace":
            raise RuntimeError("Task33 capture is fixed to complete /workspace and the public2GiB contract")
        destination = Path(destination)
        if destination.exists():
            raise ValueError("Capture destination must be fresh")
        destination.mkdir(parents=True)
        container = self._bridge_container_id
        pause = await asyncio.create_subprocess_exec(*self._engine_cmd("pause", container), stdout=asyncio.subprocess.PIPE, stderr=asyncio.subprocess.PIPE)
        _, error = await pause.communicate()
        if pause.returncode:
            raise RuntimeError("Cannot quiesce the bound candidate CID: " + error.decode(errors="replace"))
        try:
            if shutil.disk_usage(destination).free < HOST_RESERVE_BYTES + 16 * 1024**2:
                raise RuntimeError("Insufficient operator disk reserve for bounded capture")
            with tempfile.TemporaryFile(dir=destination.parent) as archive:
                process = await asyncio.create_subprocess_exec(*self._engine_cmd("cp", container + ":/workspace/.", "-"), stdout=asyncio.subprocess.PIPE, stderr=asyncio.subprocess.PIPE)
                async def stream():
                    # Check the retained disk reserve incrementally. No2GiB
                    # preallocation and no RAM buffer proportional to artifact.
                    class Sink:
                        def write(self, chunk):
                            if shutil.disk_usage(destination).free < HOST_RESERVE_BYTES + len(chunk):
                                raise RuntimeError("Operator2GiB disk reserve reached")
                            archive.write(chunk)
                    return await copy_bounded(process.stdout, Sink())
                try:
                    try:
                        _, stderr, _ = await asyncio.wait_for(asyncio.gather(stream(), process.stderr.read(), process.wait()), timeout=120)
                    except ValueError as exc:
                        raise CandidateSubmissionError(str(exc)) from exc
                    if process.returncode:
                        raise RuntimeError("Bound CID capture failed: " + stderr.decode(errors="replace")[-1000:])
                finally:
                    if process.returncode is None:
                        process.kill()
                        await process.wait()
                archive.seek(0)
                with tarfile.open(fileobj=archive) as bundle:
                    try:
                        validate_tar_members(bundle.getmembers())
                        bundle.extractall(destination, filter="data")
                    except ValueError as exc:
                        raise CandidateSubmissionError(str(exc)) from exc
            try:
                manifest(destination)
            except ValueError as exc:
                raise CandidateSubmissionError(str(exc)) from exc
        finally:
            unpause = await asyncio.create_subprocess_exec(*self._engine_cmd("unpause", container), stdout=asyncio.subprocess.PIPE, stderr=asyncio.subprocess.PIPE)
            _, error = await unpause.communicate()
            if unpause.returncode:
                raise RuntimeError("Cannot resume the same bound CID: " + error.decode(errors="replace"))
        return destination
