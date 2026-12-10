from pathlib import Path
import json,csv,math
from fractions import Fraction
def expected(root,changed=False):
    root=Path(root)/'input';case=json.loads((root/'case.json').read_text());annual=list(csv.DictReader((root/'sources/CB2-BD-013-projection-annual.csv').open()));term=list(csv.DictReader((root/'sources/CB2-BD-013-projection-termly.csv').open()))
    out={s:{} for s in ['Summary','Inputs','Facts','Evidence','Workflow','Months','Audit']}
    def row(sheet,n,vals):
        for i,v in enumerate(vals,1):
            q=i;col=''
            while q:q,r=divmod(q-1,26);col=chr(65+r)+col
            out[sheet][col+str(n)]=v
    factrows=[]
    for c in case['cohorts']:
        a=next(r for r in annual if r['time_period']=='202425' and r['geographic_level']=='Local authority' and r['la_name']==c['local_authority'] and r['education_phase']==c['phase'])
        n=next(r for r in annual if r['time_period']=='202425' and r['geographic_level']=='National' and r['education_phase']==c['phase'])
        t=next(r for r in term if r['time_period']=='202425' and r['geographic_level']=='Local authority' and r['la_name']==c['local_authority'] and r['education_phase']==c['phase'] and r['time_identifier']=='Autumn term')
        values=[int(r[k]) for r,k in [(a,'enrolments'),(a,'enrolments_pa_10_exact'),(a,'enrolments_pa_50_exact'),(n,'enrolments'),(n,'enrolments_pa_10_exact'),(t,'enrolments'),(t,'enrolments_pa_10_exact')]]
        excess=Fraction(values[1],values[0])-Fraction(values[4],values[3]);target=math.ceil(Fraction(values[2],5));factrows.append((excess,c['key'],[c['key'],c['local_authority'],c['phase']]+values+[float(excess),target]))
    factrows.sort(key=lambda r:(-r[0],r[1]));keys=[r[1] for r in factrows];targets={r[1]:r[2][-1] for r in factrows}
    for n,(_,key,values) in enumerate(factrows,2):row('Facts',n,values)
    accepted={};audit={}
    for key in keys:
        for month in [1,2]:
            rs=[r for r in case['records'] if r['cohort']==key and r['month']==month];approved=sorted((r for r in rs if r['status']=='approved'),key=lambda r:r['version']);accepted[key,month]=approved[-1]
            for r in rs:audit[r['record']]='accepted' if r==approved[-1] else r['status'] if r['status']!='approved' else 'superseded'
    for n,r in enumerate(case['records'],2):row('Audit',n,[r['record'],audit[r['record']]])
    for month in [1,2]:
        for i,key in enumerate(keys):
            a=accepted[key,month];row('Evidence',2+i+(month-1)*10,[f'{key}-M{month}',a['record'],a['new_attended'],a['followup_completed']])
    historical={};plans={};due={};remaining=dict(targets)
    for month in [1,2,3]:
        due[month]={k:(0 if month==1 else math.ceil(Fraction(accepted[k,month-1]['new_attended'],2))+(max(0,due[2][k]-accepted[k,2]['followup_completed']) if month==3 else 0)) for k in keys}
        hours=170 if changed and month==3 else case['monthly_hours'][month-1]
        room=(hours-sum(due[month].values()))//2;plans[month]={}
        for key in keys:
            allocation=min(remaining[key],max(0,room));room-=allocation;plans[month][key]=allocation
            if month<=2:
                a=accepted[key,month]
                if a['new_attended']>allocation or a['followup_completed']>due[month][key]:raise RuntimeError('Authored actual exceeds plan; case defect')
                remaining[key]-=a['new_attended']
        if month==3:
            for key in keys:remaining[key]-=plans[3][key]
    for n,key in enumerate(keys,2):row('Workflow',n,[key,targets[key],plans[1][key],accepted[key,1]['new_attended'],due[2][key],plans[2][key],accepted[key,2]['new_attended'],accepted[key,2]['followup_completed'],due[3][key],plans[3][key],remaining[key]])
    spent=0;allcost=[]
    for month in [1,2,3]:
        new=sum(accepted[k,month]['new_attended'] for k in keys) if month<=2 else sum(plans[3].values())
        fu=sum(accepted[k,month]['followup_completed'] for k in keys) if month<=2 else sum(due[3].values());hours=2*new+fu;cost=hours*(42 if changed and month==3 else 35);travel=8*new+4*fu;expense=cost+travel;spent+=expense;allcost.append(expense)
        row('Months',month+1,[month,new,fu,hours,cost,travel,expense,27000-spent,'OK' if hours<=(170 if changed and month==3 else case['monthly_hours'][month-1]) else 'OVER'])
    summary=[('Target new contacts',sum(targets.values())),('Confirmed unique contacts',sum(accepted[k,m]['new_attended'] for k in keys for m in [1,2])),('Month 3 new contacts',sum(plans[3].values())),('Month 3 follow-up obligations',sum(due[3].values())),('Unserved after month 3',sum(remaining.values())),('Three-month expense',spent),('Budget remaining',27000-spent)]
    for n,(label,v) in enumerate(summary,2):row('Summary',n,[label,v])
    for n,v in enumerate([.2,.5,2,1,35,42 if changed else 35,8,4,27000,240,240,170 if changed else 220],2):out['Inputs']['B'+str(n)]=v
    return out
