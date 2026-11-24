"""Fresh episode only. Reused volumes fail closed; never erase old evidence."""
import uuid
from pathlib import Path


def initialize(trusted, bridge):
    trusted, bridge=Path(trusted),Path(bridge)
    trusted.mkdir(parents=True,exist_ok=True);bridge.mkdir(parents=True,exist_ok=True)
    if any(trusted.iterdir()) or any(bridge.iterdir()):
        raise RuntimeError('fresh_named_volumes_required_archive_previous_episode_first')
    epoch=str(uuid.uuid4())
    (trusted/'commitment-epoch.txt').write_text(epoch+'\n')
    return epoch


if __name__=='__main__':initialize('/trusted-state','/commitment-state')
