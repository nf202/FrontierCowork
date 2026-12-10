"""Host-invoked backend capture after stage 5; never mounted in the solver."""
import base64
import hashlib
import json
import os
import stat
from pathlib import Path


def main():
    path = Path('/workspace/output/clarification.json')
    record = {'task_id': 'CB-R2-020', 'after_stage': 5, 'schema': 1}
    # Missing/nonregular/oversized submissions are business-invalid, not a reason
    # to read arbitrary filesystem targets or fail the whole capture service.
    try:
        if path.parent.is_symlink():
            raise ValueError('symlink output directory')
        fd = os.open(path, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK)
        with os.fdopen(fd, 'rb') as stream:
            info = os.fstat(stream.fileno())
            if not stat.S_ISREG(info.st_mode) or info.st_size > 1048576:
                raise ValueError('request must be a regular file of at most 1 MiB')
            raw = stream.read(1048577)
            if len(raw) > 1048576:
                raise ValueError('request exceeds 1 MiB')
        record.update(status='captured', size=len(raw),
                      sha256=hashlib.sha256(raw).hexdigest(),
                      content_base64=base64.b64encode(raw).decode('ascii'))
    except (OSError, ValueError) as error:
        record.update(status='unavailable', reason=type(error).__name__)
    # A second collection must not replace the frozen handover silently.
    with Path('/trusted-state/clarification-handover.json').open('x') as stream:
        json.dump(record, stream, indent=2)
        stream.write('\n')


if __name__ == '__main__':
    main()
