"""Trusted installation; sensitive credentials only inside trusted services."""
import json, os, shutil, subprocess
from pathlib import Path
from initialize_commitments import initialize
initialize('/trusted-state','/commitment-state')
BASE=Path('/home/frappe/frappe-bench'); SITE='business.real50.localhost'
SECRET={k:Path('/run/secrets/'+k).read_text().strip() for k in ['db_password','admin_password']}
def call(command,phase,cwd=BASE):
    r=subprocess.run(command,cwd=cwd,user='frappe',group='frappe',extra_groups=[],capture_output=True,text=True)
    if r.returncode:
        out=(r.stdout+r.stderr)[-12000:]
        for x in SECRET.values():out=out.replace(x,'[REDACTED]')
        print(out,flush=True);raise RuntimeError(phase+' failed')
    print(json.dumps({'phase':phase,'ok':True}),flush=True)
sites=BASE/'sites';sites.mkdir(exist_ok=True)

# Serve the installed upstream app assets through the upstream Nginx frontend.
assets=sites/'assets';assets.mkdir(exist_ok=True)
for app in ['frappe','erpnext']:
    link=assets/app
    if not link.exists():link.symlink_to(BASE/'apps'/app/app/'public',target_is_directory=True)

(sites/'apps.txt').write_text('frappe\nerpnext\n')
(sites/'common_site_config.json').write_text(json.dumps({'db_host':'db','db_port':3306,'redis_cache':'redis://redis:6379/0','redis_queue':'redis://redis:6379/1','redis_socketio':'redis://redis:6379/1','default_site':SITE,'serve_default_site':True,'host_name':'http://'+SITE,'allow_tests':False,'server_script_enabled':False}))
subprocess.run(['chown','-R','frappe:frappe',str(sites),str(BASE/'logs')],check=True)
if not (sites/SITE/'site_config.json').exists():
    call(['bench','new-site',SITE,'--no-mariadb-socket','--db-host','db','--db-root-username','root','--db-root-password',SECRET['db_password'],'--admin-password',SECRET['admin_password'],'--install-app','erpnext','--set-default'],'install_upstream')
call(['bench','--site',SITE,'execute','erpnext.setup.setup_wizard.operations.install_fixtures.install','--kwargs',json.dumps({'country':'United Kingdom'})],'country_fixtures')
call([str(BASE/'env/bin/python'),'-B','/runtime/seed.py'],'seed')
workspace=Path('/workspace');workspace.mkdir(exist_ok=True)
shutil.copytree('/public',workspace,dirs_exist_ok=True)
shutil.copyfile('/task/instruction.md',workspace/'instruction.md')
private=sites/SITE/'private/r2'
for n in ['auth.json','initial.json','schema.json']:shutil.copyfile(private/n,workspace/n)
(workspace/'out').mkdir(exist_ok=True)
subprocess.run(['chown','-R','1000:1000',str(workspace)],check=True);os.chmod(workspace/'auth.json',0o600)
state=Path('/trusted-state');state.mkdir(exist_ok=True)
r=subprocess.run([str(BASE/'env/bin/python'),'-B','/runtime/native_snapshot.py'],cwd=sites,user='frappe',group='frappe',extra_groups=[],capture_output=True,text=True,check=True)
(state/'before.json').write_text(r.stdout)
subprocess.run(['chown','-R','1000:1000',str(state)],check=True)
subprocess.run(['chmod','-R','a+rX',str(state)],check=True)
