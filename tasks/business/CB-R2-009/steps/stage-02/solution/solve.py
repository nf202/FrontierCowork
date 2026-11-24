"""Group A author implementation: task-specific native arithmetic and review workflow.
Only public configuration and current source projection are read. No verifier access.
"""
from pathlib import Path
import json,csv,subprocess,sys,hashlib,collections
from openpyxl import load_workbook,Workbook
from openpyxl.chart import BarChart,Reference
from openpyxl.styles import Font,Alignment,PatternFill
from openpyxl.worksheet.page import PageMargins
I=Path('/workspace/input');O=Path('/workspace/output');O.mkdir(exist_ok=True,parents=True)
cfg=json.loads((I/'schema.json').read_text());policy=json.loads((I/'policy.json').read_text());mode=cfg['mode'];book=O/'analysis.xlsx';w=load_workbook(book if book.exists() else I/'analysis.xlsx')
# Projection is derivable from retained source CSV; never silently impute a missing source value.
if cfg.get('visual_scope_required') and policy['scope']=='read_visual_brief':
 # Author reference interpretation after actual inspection of frozen visual input.
 policy['scope']=('France' if policy['version']=='v1' else 'Germany') if mode=='country' else '2'
 print(json.dumps({'reference_visual_interpretation':policy['scope'],'input_sha256':hashlib.sha256((I/'visual-review.png').read_bytes()).hexdigest(),'basis':'preinspected_by_author_not_a_new_model_vision_trace'}))
rows=json.loads((I/'projection.json').read_text());s=w[cfg['table']];notes={str(s.cell(r,1).value):s.cell(r,len(cfg['headers'])).value for r in range(2,s.max_row+1)}
s.delete_rows(2,s.max_row)
for c,k in enumerate(cfg['headers'],1):s.cell(1,c,k)
for r,data in enumerate(rows,2):
 for c,value in enumerate(data,1):s.cell(r,c,value)
 s.cell(r,len(cfg['headers']),notes.get(str(data[0]),''))
p=w['Policy'];p['B2']=policy['threshold'];p['B3']=policy['scope'];p['B4']=policy['version'];p['B5']=policy.get('capacity_hours',0)
end=len(rows)+1
for r,data in enumerate(rows,2):
 if mode=='bridge':
  fs={7:f'=E{r}+F{r}',8:f'=IF(D{r}="known",G{r},0)',9:f'=IF(D{r}="unknown",G{r},0)',10:f'=IF(F{r}<0,"review_cancellation","no_cancellation")'}
 elif mode=='crossmonth':
  fs={7:f'=E{r}+F{r}',8:f'=IF(F{r}<0,"unmatched_cancellation","none")',9:f'=IF(D{r}="unknown",G{r},0)'}
 elif mode=='country':
  fs={6:f'=D{r}+E{r}',7:f'=IF(B{r}=Policy!$B$3,F{r},0)'}
 elif mode=='tiers':
  fs={7:f'=E{r}+F{r}',8:f'=IF(D{r}="unknown","unknown_customer",IF(LEFT(C{r},1)="C","cancellation",IF(G{r}<=0,"nonpositive",IF(G{r}>=Policy!$B$2,"priority","standard"))))',9:f'=IF(OR(H{r}="priority",H{r}="standard"),G{r},0)'}
 elif mode=='contribution':
  fs={7:f'=E{r}+F{r}',8:f'=IF(AND(B{r}>="2011-01",B{r}<="2011-11"),1,0)',9:f'=IF(Policy!$B$3="comparable",G{r}*H{r},G{r})'}
 elif mode=='outcome':
  fs={6:f'=IF(D{r}=0,"",E{r}/D{r})',7:f'=IF(OR(B{r}="NaN",C{r}="NaN"),0,D{r})',8:f'=IF(SUM($D$2:$D${end})=0,"",D{r}/SUM($D$2:$D${end}))'}
 elif mode=='sentinel':
  fs={7:f'=IF(D{r}=-1,"no_previous",IF(D{r}>=0,"elapsed_days","invalid_days"))',8:f'=IF(OR(AND(D{r}=-1,E{r}>0),AND(D{r}>=0,E{r}=0)),1,0)',9:f'=IF(D{r}<0,"",D{r})'}
 elif mode=='versions':
  fs={6:f'=IF(D{r}=0,"",E{r}/D{r})',7:f'=IF(Policy!$B$3="separate",C{r},IF(C{r}="NaN","unknown","known_history"))',8:f'=IF(C{r}="NaN",0,D{r})'}
 elif mode=='capacity':
  fs={6:f'=E{r}/3600',7:f'=IF(D{r}=0,"",E{r}/D{r})',8:f'=IF(G{r}=0,"",INT(Policy!$B$5*3600/G{r}))',9:f'=IF(SUM($E$2:$E${end})=0,0,E{r}/SUM($E$2:$E${end}))'}
 elif mode=='strata':
  fs={10:f'=SUM(D{r}:I{r})'}
 elif mode=='cleaning':
  fs={10:f'=SUM(D{r}:I{r})',12:f'=J{r}-K{r}',13:f'=IF(MAX(D{r}:I{r})>Policy!$B$2,"review_large_value","retain")'}
 elif mode=='visual':
  fs={10:f'=SUM(D{r}:I{r})',11:f'=IF(J{r}=0,0,MAX(D{r}:I{r})/J{r})',12:f'=IF(K{r}>=Policy!$B$2,1,0)',13:f'=IF(Policy!$B$3="all",1,IF(C{r}=VALUE(Policy!$B$3),1,0))'}
 else:raise ValueError(mode)
 for c,f in fs.items():s.cell(r,c,f)
# Different analytical contracts deliberately have different downstream structures.
q=w['Summary'];q.delete_rows(1,q.max_row)
metrics={}
def add(key,formula):
 row=q.max_row+1 if q.cell(1,1).value is not None else 1;q.cell(row,1,key);q.cell(row,2,formula);metrics[key]=row
T="'"+cfg['table']+"'!"
if mode in ['bridge','crossmonth','tiers','contribution']:
 add('positive_gbp',f'=SUM({T}E2:E{end})');add('negative_gbp',f'=SUM({T}F2:F{end})');add('net_gbp',f'=SUM({T}G2:G{end})')
 if mode=='bridge':add('known_net_gbp',f'=SUM({T}H2:H{end})');add('unknown_net_gbp',f'=SUM({T}I2:I{end})')
 if mode=='crossmonth':
  for month in sorted({r[1] for r in rows}):add('posting_month_'+month,f'=SUMIF({T}B2:B{end},"{month}",{T}G2:G{end})')
  add('unknown_net_gbp',f'=SUM({T}I2:I{end})');add('cancellation_groups',f'=COUNTIF({T}H2:H{end},"unmatched_cancellation")')
 if mode=='tiers':
  for tier in ['priority','standard','unknown_customer','cancellation','nonpositive']:add('invoice_'+tier,f'=COUNTIF({T}H2:H{end},"{tier}")')
  add('eligible_gbp',f'=SUM({T}I2:I{end})')
 if mode=='contribution':
  add('comparable_gbp',f'=SUMIF({T}H2:H{end},1,{T}G2:G{end})');add('display_gbp',f'=SUM({T}I2:I{end})');add('observed_lines',f'=SUM({T}D2:D{end})')
elif mode=='country':
 add('full_net_gbp',f'=SUM({T}F2:F{end})');add('focus_net_gbp',f'=SUM({T}G2:G{end})')
 for country in sorted({r[1] for r in rows}):add(country,f'=SUMIF({T}B2:B{end},"{country}",{T}F2:F{end})')
elif mode in ['outcome','versions']:
 add('observations',f'=SUM({T}D2:D{end})');add('yes',f'=SUM({T}E2:E{end})');add('observed_rate','=IF(B1=0,"",B2/B1)')
 add('known_coverage',f'=SUM({T}{"G" if mode=="outcome" else "H"}2:{"G" if mode=="outcome" else "H"}{end})/B1')
 if mode=='versions':
  for group in (['unknown','known_history'] if policy['scope']=='pooled' else sorted({r[2] for r in rows})):add('history_'+group,f'=SUMIF({T}G2:G{end},"{group}",{T}D2:D{end})')
elif mode=='sentinel':
 add('observations',f'=COUNTA({T}A2:A{end})');add('no_previous',f'=COUNTIF({T}G2:G{end},"no_previous")');add('contradictions',f'=SUM({T}H2:H{end})');add('elapsed_mean',f'=IF(COUNT({T}I2:I{end})=0,"",AVERAGE({T}I2:I{end}))')
elif mode=='capacity':
 add('observations',f'=SUM({T}D2:D{end})');add('actual_seconds',f'=SUM({T}E2:E{end})');add('actual_hours','=B2/3600');add('overall_mean_seconds','=IF(B1=0,"",B2/B1)');add('scenario_observations','=IF(B4=0,"",INT(Policy!B5*3600/B4))')
elif mode=='strata':
 q.append(['stratum','n','total','mean','median','small_sample'])
 for channel in [1,2]:
  for region in [1,2,3]:
   ids=[j+2 for j,x in enumerate(rows) if x[1]==channel and x[2]==region];r=q.max_row+1
   # All source rows retained, group values linked into contiguous helper column.
   helper=w['GroupValues'];col=1+(channel-1)*3+region-1;helper.cell(1,col,f'{channel}/{region}')
   for i,j in enumerate(ids,2):helper.cell(i,col,f'={T}J{j}')
   from openpyxl.utils import get_column_letter
   c=get_column_letter(col);rr=len(ids)+1
   q.append([f'{channel}/{region}',f'=COUNT(GroupValues!{c}2:{c}{rr})',f'=SUM(GroupValues!{c}2:{c}{rr})',f'=IF(B{r}=0,"",C{r}/B{r})',f'=MEDIAN(GroupValues!{c}2:{c}{rr})',f'=IF(B{r}<Policy!$B$2,"small_sample","")'])
elif mode=='cleaning':
 add('restored_source_total',f'=SUM({T}J2:J{end})');add('inherited_cleaned_total',f'=SUM({T}K2:K{end})');add('restoration_delta',f'=SUM({T}L2:L{end})');add('marked_records',f'=COUNTIF({T}M2:M{end},"review_large_value")')
elif mode=='visual':
 q.append(['category','full_amount','display_amount'])
 for c,k in enumerate(['Fresh','Milk','Grocery','Frozen','Detergents_Paper','Delicassen'],4):
  from openpyxl.utils import get_column_letter
  col=get_column_letter(c);q.append([k,f'=SUM({T}{col}2:{col}{end})',f'=SUMIF({T}M2:M{end},1,{T}{col}2:{col}{end})'])
 q['E1']='review_count';q['F1']=f'=SUM({T}L2:L{end})'
 q['E2']='display_records';q['F2']=f'=SUM({T}M2:M{end})'
# Preserve a real old-policy results archive rather than rewriting it at each round.
if mode=='versions' and not (O/'prior-summary.json').exists():
 (O/'prior-summary.json').write_text(json.dumps({'version':policy['version'],'scope':policy['scope'],'observations':sum(r[3] for r in rows),'yes':sum(r[4] for r in rows)},indent=2))
if cfg.get('visual'):
 d=w['Dashboard'];d.delete_rows(6,max(0,d.max_row-5));d['A6']='group';d['B6']='published_net' if mode=='country' else 'expenditure';d['C6']='focus_net' if mode=='country' else 'display_expenditure'
 if mode=='country':
  keys=sorted({r[1] for r in rows})
  for r,key in enumerate(keys,7):d.cell(r,1,key);d.cell(r,2,f'=Summary!B{metrics[key]}');d.cell(r,3,f'=IF(A{r}=Policy!$B$3,B{r},0)')
 else:
  keys=['Fresh','Milk','Grocery','Frozen','Detergents_Paper','Delicassen']
  for r,key in enumerate(keys,7):d.cell(r,1,key);d.cell(r,2,f'=Summary!B{r-5}');d.cell(r,3,f'=Summary!C{r-5}')
 existing=d._charts;chart=existing[0] if existing else BarChart();chart.series=[];chart.type='bar';chart.title='Observed source totals and current review scope';chart.add_data(Reference(d,min_col=2,max_col=3,min_row=6,max_row=6+len(keys)),titles_from_data=True);chart.set_categories(Reference(d,min_col=1,min_row=7,max_row=6+len(keys)));chart.width=24;chart.height=14 if mode=='visual' else 18;chart.y_axis.title='GBP net, not profit' if mode=='country' else 'Published monetary units';chart.x_axis.title='Source group';chart.legend.position='b';chart.anchor='E7';chart.y_axis.scaling.min=None;d._charts=[chart]
 if mode=='visual':
  d['A17']='Record annual total band';d['B17']='All records';d['C17']='Selected records'
  bands=[('0 to 10000',0,10000),('10000 to 25000',10000,25000),('25000 to 50000',25000,50000),('50000 to 100000',50000,100000),('Over 100000',100000,1e99)]
  for rr,(label,lo,hi) in enumerate(bands,18):
   d.cell(rr,1,label);d.cell(rr,2,f'=COUNTIFS(Evidence!J2:J{end},">{lo}",Evidence!J2:J{end},"<={hi}")');d.cell(rr,3,f'=COUNTIFS(Evidence!J2:J{end},">{lo}",Evidence!J2:J{end},"<={hi}",Evidence!M2:M{end},1)')
  distribution=BarChart();distribution.type='bar';distribution.title='Annual record distribution: original values retained';distribution.add_data(Reference(d,min_col=2,max_col=3,min_row=17,max_row=22),titles_from_data=True);distribution.set_categories(Reference(d,min_col=1,min_row=18,max_row=22));distribution.width=24;distribution.height=14;distribution.legend.position='b';distribution.y_axis.title='Observation count';d.add_chart(distribution,'E40')
 for row in d:
  for cell in row:cell.alignment=Alignment(wrap_text=True,vertical='center');cell.font=Font(name='Liberation Sans',size=10)
 for col in ['A','B','C','D']:d.column_dimensions[col].width=20
 for r in range(1,6):d.merge_cells(start_row=r,start_column=1,end_row=r,end_column=12);d.row_dimensions[r].height=28
 d.print_area='A1:U'+str(max(76 if mode=='visual' else 45,len(keys)+9));d.page_setup.orientation='landscape';d.page_setup.paperSize=d.PAPERSIZE_A3;d.page_setup.fitToWidth=1;d.page_setup.fitToHeight=1;d.sheet_properties.pageSetUpPr.fitToPage=True;d.page_margins=PageMargins(left=.2,right=.2,top=.2,bottom=.2)
for sheet in w:
 sheet.freeze_panes='B2'
 if sheet.title!=cfg['table']:
  for cell in sheet[1]:cell.font=Font(bold=True)
if cfg.get('decision_chain'):
 sys.path.insert(0,'/solution');from decision_chain import update
 update(w,cfg,policy,rows,O)
if cfg.get('material_scope'):
 sys.path.insert(0,'/solution');from scope_reference import update as update_scope
 scope_decision=update_scope(w,cfg,rows,O)
# Native ERPNext review objects are business workflow state, not fake production transactions.
if cfg.get('erp') and cfg.get('native_mode'):
 sys.path.insert(0,'/workspace');sys.path.insert(0,'/solution');from client import NativeClient
 from native_business import apply
 apply(w,cfg,policy,NativeClient('/workspace/auth.json',O/'native-api.jsonl'),json.loads(Path('/workspace/initial.json').read_text()),list(csv.DictReader((I/'source.csv').open())))
elif cfg.get('erp'):
 sys.path.insert(0,'/workspace');from client import NativeClient
 from urllib.parse import quote
 client=NativeClient('/workspace/auth.json',O/'native-api.jsonl');initial=json.loads(Path('/workspace/initial.json').read_text());found=client.request('GET','/api/resource/Issue?fields='+quote(json.dumps(['name','subject','description']))+'&limit_page_length=1000')['data'];by={x['subject']:x for x in found};links=w['NativeLinks'];links.delete_rows(2,links.max_row)
 for group in policy['review_groups']:
  subject=cfg['task_id']+' '+group;fields={'subject':subject,'company':initial['company'],'status':'Open','priority':'High' if ('unknown' in group or 'cancel' in group) else 'Medium','resolution_details':'Evidence-only review; no customer payment, original sale matching, refund or notification authorized.'}
  if subject in by:name=by[subject]['name'];client.request('PUT','/api/resource/Issue/'+quote(name),fields)
  else:fields['description']='Constructed evidence review. '+cfg['task_id']+' group '+group+'; real source records are located in analysis.xlsx and retained source.csv.';name=client.request('POST','/api/resource/Issue',fields)['data']['name']
  links.append([group,name,'Open'])
with __import__('tempfile').TemporaryDirectory() as tmp:
 tmp=Path(tmp);w.save(tmp/'draft.xlsx');subprocess.run(['/usr/bin/python3','/opt/r50-office/native_calc.py','--input',str(tmp/'draft.xlsx'),'--output',str(book)],check=True)
# Cross-file export is a dependent editable deliverable with explicit refresh and content binding.
if cfg.get('cross'):
 data=load_workbook(book,data_only=True);handoff=O/'handoff.xlsx';hb=load_workbook(handoff) if handoff.exists() else Workbook();h=hb.active;h.title='ImportedSummary';h.delete_rows(1,h.max_row)
 for row in data['Summary'].iter_rows(values_only=True):h.append(list(row))
 if 'Control' not in hb:hb.create_sheet('Control')
 control=hb['Control'];control['A1']='source_workbook_sha256';control['B1']=hashlib.sha256(book.read_bytes()).hexdigest();control['A2']='policy_version';control['B2']=policy['version'];control['A3']='numeric_rows';control['B3']=f'=COUNT(ImportedSummary!B1:B{h.max_row})'
 if cfg.get('native_mode')=='invoice_drafts':
  if 'ActionPlan' not in hb:hb.create_sheet('ActionPlan')
  act=hb['ActionPlan'];act.delete_rows(1,act.max_row);act.append(['invoice_key','native_invoice','source_net_gbp','downstream_allowed','analysis_reserve_gbp'])
  for rr,values in enumerate(data['NativeDecision'].iter_rows(min_row=2,values_only=True),2):act.append(list(values[:4])+[f'=IF(D{rr}=1,C{rr}*0.1,0)'])
 if cfg.get('decision_chain'):
  from decision_chain import export
  export(data,hb)
 if cfg.get('material_scope') and cfg['task_id'].endswith('009'):
  from scope_reference import export as export_scope
  export_scope(data,hb)
 hb.save(handoff);subprocess.run(['/usr/bin/python3','/opt/r50-office/native_calc.py','--input',str(handoff),'--output',str(O/'handoff-native.xlsx')],check=True);(O/'handoff-native.xlsx').replace(handoff)
if cfg.get('visual'):
 with __import__('tempfile').TemporaryDirectory() as tmp:
  tmp=Path(tmp);render=load_workbook(book)
  for sheet in render:sheet.sheet_state='visible' if sheet.title=='Dashboard' else 'hidden'
  render.active=render.sheetnames.index('Dashboard');render.save(tmp/'dashboard.xlsx');subprocess.run(['libreoffice','-env:UserInstallation=file://'+str(tmp/'profile'),'--headless','--convert-to','pdf','--outdir',str(O),str(tmp/'dashboard.xlsx')],check=True);subprocess.run(['pdftoppm','-scale-to','1800','-singlefile','-png',str(O/'dashboard.pdf'),str(O/'dashboard')],check=True)
(O/'handoff.md').write_text(cfg['limitations']+'\nCurrent constructed policy '+json.dumps(policy,ensure_ascii=False)+'. Source projection remains traceable through source_row/invoice/group keys; unknowns and negative observations are retained. Read current native workbook and review notes before a refresh. Recalculate formulas with LibreOffice; regenerate the separate handoff export after upstream edits where present. No actual refunds, payment, notifications or company identities are inferred.\n')
print(json.dumps({'task':cfg['task_id'],'mode':mode,'rows':len(rows),'policy':policy['version']}))

if cfg.get('material_scope'):
 with (O/'handoff.md').open('a') as f:f.write('\nCommission resolution: '+scope_decision['rationale']+'\nRejected interpretations: '+json.dumps(scope_decision['rejected_alternatives'])+'\n')
