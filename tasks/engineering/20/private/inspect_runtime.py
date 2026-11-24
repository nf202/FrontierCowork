import hashlib,json,os,subprocess
from pathlib import Path
forbidden_names={'task23','routes_broken.rou.xml','canonical_baseline.csv','SFH.idf','Denver_current_TMY.epw','ALE','ale_latest'}
hits=[];keys=[]
for top in ['/usr','/etc']:
    for root,dirs,files in os.walk(top):
        dirs[:]=[d for d in dirs if not Path(root,d).is_symlink()]
        for name in files:
            p=Path(root,name)
            if any(n.lower() in name.lower() for n in forbidden_names if n!='ALE'):hits.append(str(p))
            if p.suffix in ('.key','.pem') and ('private' in p.parts or name.lower().endswith('key.pem')):keys.append(str(p))
versions={}
for name,cmd in [('python',['/usr/bin/python3','--version']),('energyplus',['energyplus','--version']),('sumo',['sumo','--version']),('scientific',['/usr/bin/python3','-c','import numpy,scipy;print(numpy.__version__,scipy.__version__)'])]:
    p=subprocess.run(cmd,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,text=True);versions[name]={'returncode':p.returncode,'output':p.stdout}
print(json.dumps({'schema':'riverbend-runtime-cleanliness/v1','unexpected_legacy_roots':[p for p in ['/task','/shared','/submission','/candidate'] if Path(p).exists()],'forbidden_benchmark_name_hits':hits,'private_key_paths':keys,'versions':versions,'software_notice_roots':['/usr/share/doc','/EnergyPlus-22.1.0-ed759b17ee-Linux-Ubuntu18.04-x86_64']},indent=2))
