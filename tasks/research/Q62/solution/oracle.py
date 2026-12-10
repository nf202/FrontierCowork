import shutil,json,hashlib,subprocess
from pathlib import Path
source=Path('/solution/reference_artifacts');dest=Path('/work/out')
protected=[]
unchanged=set([])
for path in sorted(source.rglob('*')):
 relative=path.relative_to(source);target=dest/relative
 if relative.parts[0] in protected:continue
 if str(relative) in unchanged and target.is_file():continue
 if path.is_file():
  target.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(path,target)
for version,sub in [('/opt/sqlalchemy14/bin/python','old_version'),('/opt/sqlalchemy20/bin/python','new_version')]:
 subprocess.run([version,str(dest/'pipeline.py'),'--input-dir','/work/input','--output-dir',str(dest/sub),'--stage','complete','--prior-dir',str(dest/sub)],cwd='/work',check=True)
subprocess.run(['/opt/sqlalchemy20/bin/python',str(dest/'pipeline.py'),'--input-dir','/work/input','--output-dir',str(dest),'--stage','complete','--prior-dir',str(dest)],cwd='/work',check=True)
