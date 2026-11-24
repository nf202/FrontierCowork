#!/usr/bin/env python3
"""Host-only public numeric-boundary conformance checks; no native invocation."""
import argparse, json
from pathlib import Path
import engine
class Text:
    def __init__(self,value): self.value=value
    def read_text(self): return self.value
def main():
    ap=argparse.ArgumentParser(); ap.add_argument('--output',type=Path,required=True); args=ap.parse_args()
    assets=engine.HERE.parent/'public/starter/assets'
    base=(assets/'power.cir').read_text().replace('.param VIN=5','.param VIN=1.5').replace('Rwire in out 0.2','Rwire in out 0.006')
    cases=[]
    inputs=[('vin_min',base.replace('VIN=1.5','VIN=1.45')),('vin_max',base.replace('VIN=1.5','VIN=1.55')),('resistance_min',base.replace('0.006','0.001')),('resistance_max',base.replace('0.006','0.2'))]
    for cap in ['10u','10U','10000u','10000U','100U','0.1m','0.1M','1e-5','0.01']:
        inputs.append(('cap_'+cap,base.replace('100u',cap)))
    for name,text in inputs:
        try: result=engine.spice_params(Text(text)); cases.append({'name':name,'passed':True,'parameters':result})
        except Exception as exc: cases.append({'name':name,'passed':False,'reason':str(exc)})
    config=(assets/'openroad_config.mk').read_text()
    for key,values in {'CORE_UTILIZATION':['1','80'],'CORE_ASPECT_RATIO':['0.5','2'],'PLACE_DENSITY':['0.1','0.9']}.items():
        for value in values:
            lines=[line for line in config.splitlines() if not line.startswith('export '+key)]
            text='\n'.join(lines)+'\nexport '+key+' := '+value+'\n'
            try: result=engine.safe_config(Text(text)); cases.append({'name':key+'_'+value,'passed':True})
            except Exception as exc: cases.append({'name':key+'_'+value,'passed':False,'reason':str(exc)})
    area=config+'\nexport DIE_AREA := 0 0 400 400\nexport CORE_AREA := 1 1 399 399\n'
    try: engine.safe_config(Text(area)); cases.append({'name':'maximum_die_and_contained_core','passed':True})
    except Exception as exc: cases.append({'name':'maximum_die_and_contained_core','passed':False,'reason':str(exc)})
    report={'schema':'sf5-01-numeric-contract/v1','engine_sha256':engine.sha(engine.HERE/'engine.py'),'native_invoked':False,'passed':all(c['passed'] for c in cases),'cases':cases}
    engine.write(args.output,report); print(json.dumps({'passed':report['passed'],'cases':len(cases)})); return 0 if report['passed'] else 1
if __name__=='__main__': raise SystemExit(main())
