import hashlib,json,pathlib,subprocess,sys
P=pathlib.Path('/workspace/output');T=pathlib.Path('/public/run_study_r3.py')
for phase in ['reset','baseline','restoration']:
    cmd=[sys.executable,str(T),'--root','/public/starter','--workspace',str(P/'work'),'--phase',phase]
    if phase!='reset':cmd+=['--submission',str(P/('submission_'+phase))]
    subprocess.run(cmd,check=True)
(P/'engineering_decision.md').write_text('Release for the synthetic engineering study, not authorization for physical switching. Reconciled the S3 drawing endpoint with the XML; the late protection bulletin is authoritative for the tie and repair time. Workbooks bind the actual graph and source XML hashes. Sensor dropout rows are excluded rather than treated as measured load. Hospital and water minima are protected at every 15-minute interval; flexible lab/EV demand absorbs shedding under the revised cap. SAIFI measures interruption frequency, SAIDI expected outage duration, CAIDI conditional duration and ASAI annual availability; native EnergyPlus is rerun with distinct feeder-derived baseline/restoration loads. Earlier baseline artifacts and the ledger prefix remain intact.\n')
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
(P/'revision.json').write_text(json.dumps({'schema':'feeder-restoration-r3','revision':'r1','decision':'release','files':{str(p.relative_to(P)):sha(p) for p in sorted(P.rglob('*')) if p.is_file() and p.name!='revision.json'}},indent=2)+'\n')
