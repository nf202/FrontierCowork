import pathlib,hashlib,json,shutil
P=pathlib.Path('/workspace/output/native');S=pathlib.Path('/public/starter')
# The old evidence had fractional compensating bus counts. They are not
# physical observations and are deliberately NOT inherited by the new task.
shutil.copyfile(S/'assets/arrivals.csv',P/'submission/thermal/arrivals.csv')
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
m=json.loads((P/'revision.json').read_text());m['revision_id']='r3-reference-20261029';m['artifact_hashes']={str(p.relative_to(P/'submission')):sha(p) for p in sorted((P/'submission').rglob('*')) if p.is_file()};m['changed_files']=['sumo/network.net.xml','policies/hvac_only.py','policies/hvac_plus_charging.py'];(P/'revision.json').write_text(json.dumps(m,indent=2)+'\n')
