from pathlib import Path
import json,openpyxl
def expected(root,changed=False):
    root=Path(root)/'input';c=json.loads((root/'case.json').read_text());wb=openpyxl.load_workbook(root/'sources/ea-history.xlsx',data_only=True,read_only=True);out={s:{}for s in ['Summary','Inputs','Facts','Projects','Company','Audit']}
    def row(s,n,vals):
        for i,v in enumerate(vals,1):out[s][chr(64+i)+str(n)]=v
    def source(sheet,co,label):
        s=wb[sheet];headers=[x.value for x in s[1]];col=headers.index(co)
        hits=[r[col] for r in s.values if r[0] is not None and str(r[0]).strip().casefold()==label.casefold()]
        if len(hits)!=1 or not isinstance(hits[0],(int,float)):raise RuntimeError('EA source lookup failure')
        return hits[0]
    facts={}
    for co in c['companies']:
        prior=sum(source('13-14',part,'Total leakage (Ml/d)')for part in ([co,'Bournemouth Water']if co=='South West Water Ltd'else[co]));observed=source('24-25 OT',co,'Total leakage (Ml/d)');distribution=source('24-25 OT',co,'Distribution input');dry=source('24-25 OTDYAA',co,'Total leakage (Ml/d)');facts[co]=[co,prior,observed,distribution,dry,observed/distribution,observed-prior]
    order=sorted(facts,key=lambda co:-facts[co][5])
    if order!=c['companies']:raise RuntimeError('Author project priority mismatches source')
    for r,co in enumerate(order,2):row('Facts',r,facts[co])
    selected={};audit=[]
    for p in c['projects']:
        for phase in ['survey','repair']:
            records=[e for e in c['events']if e['project']==p['id']and e['phase']==phase];valid=[e for e in records if e['approval']=='approved'and e['day']<=c['cutoff_day']];chosen=max(valid,key=lambda e:e['version'])if valid else None;selected[p['id'],phase]=chosen
            for e in records:audit.append([e['record'],'accepted'if e==chosen else e['approval']if e['approval']!='approved'else'future'if e['day']>c['cutoff_day']else'superseded'])
    remain=5 if changed else 7;mult=1.15 if changed else 1;company={co:[0,0]for co in order};totals={'crew':0,'verified':0,'future':0,'cost':0,'retention':0,'commitment':0}
    for r,p in enumerate(c['projects'],2):
        survey=selected[p['id'],'survey'];repair=selected[p['id'],'repair'];ss=survey['state'];rs=repair['state']if repair else'none';ready=ss=='accepted'and rs!='accepted';allocate=int(ready and p['forecast_repair_days']<=remain)
        if allocate:remain-=p['forecast_repair_days']
        future=p['repair_price']*mult*(.4 if rs=='reopened'else 1)*allocate;verified=p['forecast_saving_mld']if rs=='accepted'else 0;benefit=p['forecast_saving_mld']*allocate;retention=p['repair_price']*.2 if rs in ['accepted','reopened']else 0;commit=p['survey_cost']+p['repair_paid_to_date']+retention+future
        row('Projects',r,[p['id'],p['company'],survey['record'],ss,repair['record']if repair else'',rs,p['survey_cost'],p['repair_price'],p['forecast_repair_days'],p['forecast_saving_mld'],p['repair_paid_to_date'],int(ready),allocate,future,verified,benefit,retention,commit]);company[p['company']][0]+=verified;company[p['company']][1]+=benefit
        for k,v in zip(totals,[p['forecast_repair_days']*allocate,verified,benefit,future,retention,commit]):totals[k]+=v
    for r,co in enumerate(order,2):v,f=company[co];observed=facts[co][2];row('Company',r,[co,v,f,observed-v-f,(v+f)/observed])
    for r,values in enumerate(audit,2):row('Audit',r,values)
    values=[('Allocated crew days',totals['crew']),('Verified saving Ml per day',totals['verified']),('Future saving Ml per day',totals['future']),('Future repair cost',totals['cost']),('Unreleased retention',totals['retention']),('Total eventual commitment',totals['commitment']),('Forecast cash after future work',190000-totals['cost']),('Budget status','OK'if totals['commitment']<=250000 else'OVER')]
    for r,x in enumerate(values,2):row('Summary',r,x)
    for r,v in enumerate([5 if changed else 7,mult,.2,250000,190000],2):out['Inputs']['B'+str(r)]=v
    return out
