#!/usr/bin/env python3
"""Checkpoint-causal feedback adapter; the original starter is unmodified."""
import csv,hashlib,importlib.util,json,pathlib,sys
def configure(module):
    original=module.thermal_feedback
    def checkpoint_feedback(native_csv,output):
        original(native_csv,output)
        output=pathlib.Path(output);root=output.parent.parent
        with (root/'thermal_feedback.csv').open(newline='') as f:baseline=list(csv.DictReader(f))
        with (root/'arrivals.reconciled.csv').open(newline='') as f:baseline_arrivals=list(csv.DictReader(f))
        with (output.parent/'arrivals.full.csv').open(newline='') as f:arrivals=list(csv.DictReader(f))
        with output.open(newline='') as f:feedback=list(csv.DictReader(f))
        prefix=[i for i,r in enumerate(arrivals) if int(r['epoch'])<module.LATE_EVENT_EPOCH]
        if len(prefix)>len(baseline) or [int(arrivals[i]['epoch']) for i in prefix]!=[int(r['epoch']) for r in baseline_arrivals]:raise ValueError('checkpoint feedback prefix epoch/length mismatch')
        for i,row in zip(prefix,baseline):feedback[i]=row
        with output.open('w',newline='') as f:w=csv.DictWriter(f,fieldnames=list(feedback[0]));w.writeheader();w.writerows(feedback)
        sha=lambda p:hashlib.sha256(pathlib.Path(p).read_bytes()).hexdigest()
        (output.parent/'checkpoint_feedback_receipt.json').write_text(json.dumps({'schema':'checkpoint-causal-feedback-r3','prefix_observations_carried':len(prefix),'effective_epoch':module.LATE_EVENT_EPOCH,'baseline_feedback_sha256':sha(root/'thermal_feedback.csv'),'native_suffix_csv_sha256':sha(native_csv),'hybrid_feedback_sha256':sha(output),'native_binary_state_restart_claimed':False},indent=2,sort_keys=True)+'\n')
    module.thermal_feedback=checkpoint_feedback
def load():
    tools=pathlib.Path(__file__).resolve().parent/'starter/tools';sys.path.insert(0,str(tools));spec=importlib.util.spec_from_file_location('legacy_suffix',tools/'run_suffix.py');m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m);configure(m);return m
if __name__=='__main__':sys.exit(load().main())
