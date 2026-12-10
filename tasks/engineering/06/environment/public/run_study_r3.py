#!/usr/bin/env python3
"""Explicit r3 corrections; original historical starter remains unchanged."""
import importlib.util,pathlib,sys
def configure(module):
    old_load=module.replay_load
    def replay_load(root,*args,**kwargs):
        data=old_load(root,*args,**kwargs)
        minutes=[float(r['minute']) for r in data]
        if len(minutes)<2 or any(b<=a for a,b in zip(minutes,minutes[1:])):raise ValueError('load intervals must be strictly increasing')
        widths=[b-a for a,b in zip(minutes,minutes[1:])]+[1440-minutes[-1]]
        if any(x<=0 for x in widths):raise ValueError('load stream must finish inside the 24-hour horizon')
        for row,width in zip(data,widths):row['cost_usd']=round(float(row['delivered_kw'])*float(row['tariff_usd_kwh'])*width/60.,6)
        return data
    old_reliability=module.reliability
    def reliability(sections,params,states,transformers,consumers,relay_limits,sensors,bulletin=None,revision='unknown'):
        result=old_reliability(sections,params,states,transformers,consumers,relay_limits,sensors,bulletin,revision)
        closed={r['switch_id'] for r in states if r['state'].lower()=='closed'}
        if bulletin and bulletin.get('tie_state')=='closed':closed.add('SW_TIE')
        graph={}
        for sec in sections:
            if sec['switch'] in closed:
                graph.setdefault(sec['from'],set()).add(sec['to']);graph.setdefault(sec['to'],set()).add(sec['from'])
        if 'SW_TIE' in closed:
            tie=next(r for r in states if r['switch_id']=='SW_TIE');a=tie['from_node'];b=tie['to_node'];graph.setdefault(a,set()).add(b);graph.setdefault(b,set()).add(a)
        reached={'SUB1'};pending=['SUB1']
        while pending:
            for node in graph.get(pending.pop(),set())-reached:reached.add(node);pending.append(node)
        by_id={s['id']:s for s in sections}
        for row in result['section_rows']:row['energized']=by_id[row['section']]['to'] in reached
        return result
    module.replay_load=replay_load;module.reliability=reliability
def load():
    path=pathlib.Path(__file__).resolve().parent/'starter/tools/run_study.py';spec=importlib.util.spec_from_file_location('historical_feeder_runtime',path);m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m);configure(m);return m
if __name__=='__main__':sys.exit(load().main())
