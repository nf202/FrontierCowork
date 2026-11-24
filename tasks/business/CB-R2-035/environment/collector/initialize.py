from pathlib import Path
import shutil,json,uuid
w=Path('/workspace');t=Path('/trusted-state');t.mkdir(exist_ok=True)
if any(t.iterdir()) or any(w.iterdir()):raise RuntimeError('fresh_named_volumes_required_archive_previous_episode_first')
shutil.copytree('/seed/input',w/'input');shutil.copyfile('/seed/instruction.md',w/'instruction.md');(w/'output').mkdir()
(t/'episode.json').write_text(json.dumps({'epoch':uuid.uuid4().hex})+'\n')
import os
for p in [w,*w.rglob('*')]:os.chown(p,1000,1000)
