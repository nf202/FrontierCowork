"""Reference derives all metrics from delivered facts; no precomputed answer imports."""
import csv,json,datetime,statistics,collections,hashlib,shutil,argparse
from pathlib import Path
from openpyxl import Workbook,load_workbook
from openpyxl.styles import Font,PatternFill,Alignment
from openpyxl.chart import BarChart,Reference
from docx import Document
from docx.shared import Inches,Pt
from PIL import Image,ImageDraw,ImageFont
from office import native
FIELDS=['service_request_id','requested_datetime','closed_date','updated_datetime','status_description','agency_responsible','service_name','service_subtype','analysis_neighborhood','source','data_as_of','data_loaded_at']
METRICS=['n','closed','open','unknown','closed_share','duration_n','mean_days','median_days']
def digest(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def read(inp):
 rows=list(csv.DictReader((inp/'official/requests_2024jan.csv').open()));seen={};conflicts=[];duplicates=[]
 paths=[('initial',rows)]
 if (inp/'update/resend.csv').exists():paths.append(('resend',list(csv.DictReader((inp/'update/resend.csv').open()))))
 for origin,rr in paths:
  for i,x in enumerate(rr,2):
   key=x['service_request_id']
   if key in seen:
    if x==seen[key]:duplicates.append({'id':key,'origin':origin,'csv_row':i})
    else:conflicts.append({'id':key,'original':seen[key],'conflicting':x,'origin':origin,'csv_row':i})
   else:seen[key]=x
 bad={x['id'] for x in conflicts}
 return list(seen.values()),duplicates,conflicts,bad
def interval(r):
 if r['status_description']!='Closed' or not r['closed_date']:return None
 try:v=(datetime.date.fromisoformat(r['closed_date'][:10])-datetime.date.fromisoformat(r['requested_datetime'][:10])).days
 except ValueError:return None
 return v if v>=0 else None
def stats(rows):
 c=collections.Counter(x['status_description'] for x in rows);ds=[interval(x) for x in rows];ds=[x for x in ds if x is not None]
 return dict(zip(METRICS,[len(rows),c['Closed'],c['Open'],len(rows)-c['Closed']-c['Open'],c['Closed']/len(rows) if rows else None,len(ds),statistics.mean(ds) if ds else None,statistics.median(ds) if ds else None]))
def analyze(inp):
 rows,dup,conf,bad=read(inp);event=json.loads((inp/'update/scope_change.json').read_text()) if (inp/'update/scope_change.json').exists() else None
 def included(x):return x['service_request_id'] not in bad and (not event or (x['service_name'] in event['new_scope']['service_name_in'] and x['service_subtype'] not in event['new_scope']['service_subtype_not_in']))
 def route(x):
  if not included(x):return 'excluded'
  if event:return 'flow_obstruction_review' if x['service_subtype'] in event['route_v2']['flow_obstruction_review'] else event['route_v2']['default']
  return 'drainage' if x['service_name'] in ['Sewer Issues','Catch Basin Maintenance'] else 'pavement'
 current=[x for x in rows if included(x)];groups=[]
 for field in ['analysis_neighborhood','service_name','service_subtype','agency_responsible']:
  for v in sorted({x[field] for x in current}):groups.append((field,v,stats([x for x in current if x[field]==v])))
 for v in sorted({route(x) for x in current}):groups.append(('local_route',v,stats([x for x in current if route(x)==v])))
 return rows,current,event,dup,conf,included,route,groups

def build(inp,out):
 out.mkdir(parents=True,exist_ok=True);rows,current,event,dup,conf,included,route,groups=analyze(inp);s=stats(current);initial=stats(rows);version=2 if event else 1
 wb=Workbook();ws=wb.active;ws.title='Overview';ws.append(['Metric','Current value','Definition / denominator'])
 defs=['Unique included case IDs','Published Closed','Published Open','Other or missing status','Closed / all included','Closed with valid nonnegative dates','Mean closed-only calendar days','Median closed-only calendar days']
 for k,d in zip(METRICS,defs):ws.append([k,s[k],d])
 end=len(rows)+1
 ws['B2']=f'=COUNTIF(Cases!M2:M{end},1)'
 ws['B3']=f'=COUNTIFS(Cases!M2:M{end},1,Cases!E2:E{end},"Closed")'
 ws['B4']=f'=COUNTIFS(Cases!M2:M{end},1,Cases!E2:E{end},"Open")'
 ws['B5']='=B2-B3-B4'
 ws['B6']='=IF(B2=0,"",B3/B2)';ws['B6'].number_format='0.00%'
 ws['B7']=f'=COUNTIFS(Cases!M2:M{end},1,Cases!O2:O{end},">=0",Cases!E2:E{end},"Closed")'
 ws['B8']=f'=IF(B7=0,"",SUMIFS(Cases!O2:O{end},Cases!M2:M{end},1,Cases!E2:E{end},"Closed")/B7)' 
 ws.append(['version',version,'Local research scope; not a city change']);ws.append(['excluded',len(rows)-len(current),'All source rows retained on Cases']);ws.append(['duplicates',len(dup),'Exact repeated ID+fields; not additional cases']);ws.append(['conflicts',len(conf),'Quarantined from current statistics; no overwrite'])
 ws.column_dimensions['A'].width=23;ws.column_dimensions['B'].width=19;ws.column_dimensions['C'].width=66
 ws['A16']='Published status within current scope';ws.merge_cells('A16:C16');ws.row_dimensions[16].height=30;ws.append([])
 for i,(label,val) in enumerate([('Closed',s['closed']),('Open',s['open']),('Unknown',s['unknown'])],17):ws.cell(i,1,label);ws.cell(i,2,val)
 ws['B17']='=B3';ws['B18']='=B4';ws['B19']='=B5'
 ws['B8'].number_format='0.00';ws['B9'].number_format='0.00'
 chart=BarChart();chart.title='Published status / current scope';chart.y_axis.title='Case IDs';chart.x_axis.title='Published status';chart.add_data(Reference(ws,min_col=2,min_row=17,max_row=19));chart.set_categories(Reference(ws,min_col=1,min_row=17,max_row=19));chart.height=8;chart.width=16;chart.legend=None;ws.add_chart(chart,'A22');ws.print_area='A1:H38';ws.sheet_properties.pageSetUpPr.fitToPage=True;ws.page_setup.orientation='landscape';ws.page_setup.paperSize=ws.PAPERSIZE_A4;ws.page_setup.fitToWidth=1;ws.page_setup.fitToHeight=1
 ledger=wb.create_sheet('Cases');ledger.append(FIELDS+['included','local_route','closure_calendar_days','selection_reason','source_location'])
 for i,x in enumerate(rows,2):
  reason='conflicting ID quarantined' if any(c['id']==x['service_request_id'] for c in conf) else ('current scope' if included(x) else ('excluded subtype' if event and x['service_subtype'] in event['new_scope']['service_subtype_not_in'] else 'excluded category'))
  ledger.append([x[k] for k in FIELDS]+[int(included(x)),route(x),interval(x),reason,'official/requests_2024jan.csv record '+str(i)])
 for c in ledger[1]:ledger.column_dimensions[c.column_letter].width=24
 ledger.freeze_panes='A2';ledger.auto_filter.ref=ledger.dimensions
 st=wb.create_sheet('Breakdowns');st.append(['dimension','group']+METRICS)
 for dim,g,m in groups:st.append([dim,g]+[m[k] for k in METRICS])
 st.column_dimensions['A'].width=25;st.column_dimensions['B'].width=38
 notes=wb.create_sheet('Basis');notes.append(['Topic','Statement'])
 for a,b in [('Source','San Francisco 311 / DataSF; 311 Cases vw6y-z8j6; ODC PDDL 1.0; retrieved 2026-11-02; selected facts only; locally filtered and analyzed.'),('Dates','No timezone asserted: date(closed)-date(requested), calendar days. Open missing duration is not zero.'),('Interpretation','Closed is not first response, satisfaction, actual repair or clinical/legal compliance. Published Open is not verified present-day backlog.'),('Version','Historical rows retrieved in 2026; row timestamps in 2024; portal load 2024-09-11. No original publication vintage or category history.'),('Provenance','Official category/subtype/status remain unchanged. Research routes are constructed locally. Distinct IDs cannot be merged into incidents without more evidence.'),('Reproduction','Use the delivered Cases sheet: filter included=1 (column M); count distinct service_request_id; count status_description Closed/Open, with other states separate. Closed share = Closed count / all included IDs. For Closed rows only, subtract DATEVALUE(LEFT(requested_datetime,10)) from DATEVALUE(LEFT(closed_date,10)); omit missing/invalid/negative differences, retain same-day zero. COUNT, SUM/COUNT and MEDIAN of those calendar-day intervals reproduce duration_n, mean_days and median_days. Repeat after filtering each neighborhood, category, subtype, agency or local_route for Breakdowns. Use all original IDs for the explicitly historical Scope history baseline. All necessary facts and inclusion/route decisions are in Cases; no external script is required.')]:notes.append([a,b])
 notes.column_dimensions['A'].width=24;notes.column_dimensions['B'].width=100
 for ri in range(2,7):notes.row_dimensions[ri].height=42
 notes.row_dimensions[7].height=180
 notes.print_area='A1:B7';notes.page_setup.orientation='landscape';notes.page_setup.fitToWidth=1;notes.page_setup.fitToHeight=1;notes.sheet_properties.pageSetUpPr.fitToPage=True
 changes=wb.create_sheet('Scope history');changes.append(['Claim / measure','Initial scope (historical if v2)','Current scope','Disposition / downstream'])
 for k in METRICS:changes.append([k,initial[k],s[k],'Updated Overview, Breakdowns, report table/figure; initial retained as historical' if event else 'Initial current result'])
 changes.append(['Current cohort',len(rows),len(current),'Replace old all-four-category current claim; preserve archived draft' if event else 'No event received'])
 changes.append(['Service improvement','Not established','Not established','Both scopes use the same source cohort; selection is not a before/after intervention'])
 changes.append(['Event identity','none',event['event_id'] if event else 'none','One business version for both delivery IDs' if event else 'Await delivered facts only'])
 for col in ['A','B','C','D']:changes.column_dimensions[col].width=35 if col!='D' else 85
 du=wb.create_sheet('Duplicates');du.append(['id','source','csv_row']);[du.append([d['id'],d['origin'],d['csv_row']]) for d in dup]
 co=wb.create_sheet('Conflicts');co.append(['ID','Original selected fields','Conflicting selected fields','Action']);[co.append([c['id'],json.dumps(c['original']),json.dumps(c['conflicting']),'Retained both, quarantined']) for c in conf]
 for sheet in wb:
  sheet.freeze_panes='A2';sheet.sheet_view.zoomScale=110;sheet.row_dimensions[1].height=32
  for cell in sheet[1]:cell.font=Font(bold=True,color='FFFFFF');cell.fill=PatternFill('solid',fgColor='214D61')
  for row in sheet:
   for cell in row:cell.alignment=Alignment(vertical='top',wrap_text=True)
  if sheet!=ws:sheet.sheet_state='visible'
 wb.save(out/'response_analysis.xlsx')
 bindings={'metrics':{k:{'sheet':'Overview','cell':f'B{i}'} for i,k in enumerate(METRICS,2)}};(out/'bindings.json').write_text(json.dumps(bindings,indent=2))
 # Figure is an ordinary output, never a mandatory input modality.
 im=Image.new('RGB',(1200,400),'white');draw=ImageDraw.Draw(im)
 fontpath='/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf'
 font=ImageFont.truetype(fontpath,25);titlefont=ImageFont.truetype(fontpath,30)
 draw.text((20,10),'Published status / current research scope v'+str(version),font=titlefont,fill='#214D61')
 labels=['Closed','Open','Unknown'];vals=[s['closed'],s['open'],s['unknown']];scale=850/max(max(vals),1)
 for i,(label,val) in enumerate(zip(labels,vals)):
  y=75+i*85;draw.text((20,y+10),label,font=font,fill='black');draw.rectangle((170,y,170+val*scale,y+48),fill=['#236878','#ad7042','#777777'][i]);draw.text((180+val*scale,y+10),str(val),font=font,fill='black')
 draw.text((170,345),'Unique case IDs in current scope; source published states',font=font,fill='black');im.save(out/'status.png')

 d=Document();sec=d.sections[0];sec.top_margin=Inches(.65);sec.bottom_margin=Inches(.65);sec.left_margin=Inches(.7);sec.right_margin=Inches(.7);d.styles['Normal'].font.name='Liberation Sans';d.styles['Normal'].font.size=Pt(10)
 d.add_heading('Maintenance workflow investigation',0);d.add_paragraph('January 2024 requests • Mission and Castro/Upper Market • local research version '+str(version))
 d.add_heading('Decision brief',1)
 d.add_paragraph(f"The current research scope contains {s['n']} distinct requests: {s['closed']} published Closed, {s['open']} Open and {s['unknown']} unknown. Closed share is {s['closed_share']:.2%}. Among {s['duration_n']} Closed cases with valid dates, the mean closure interval is {s['mean_days']:.2f} calendar days and the median is {s['median_days']:g} day(s). These are descriptive records, not measured first responses or verified repairs.")
 if event:d.add_paragraph(f"The local sponsor now retains Sewer Issues and Catch Basin Maintenance, excluding Water_leak. The original {len(rows)}-case scope is historical; {len(rows)-len(current)} cases are excluded from the current meeting. Official category, subtype and status are unchanged. This is a constructed research change, not an official correction.")
 else:d.add_paragraph('The initial commission includes all four supplied categories. Pavement and drainage are local interview planning groups. No later instruction is assumed.')
 table=d.add_table(rows=1,cols=5);table.style='Light Shading Accent 1'
 for c,v in zip(table.rows[0].cells,['Area','Cases','Closed / Open','Closed share','Mean days (n)']):c.text=v
 for dim,g,m in groups:
  if dim=='analysis_neighborhood':
   for c,v in zip(table.add_row().cells,[g,str(m['n']),f"{m['closed']} / {m['open']}",f"{m['closed_share']:.2%}",f"{m['mean_days']:.2f} ({m['duration_n']})"]):c.text=v
 d.add_picture(str(out/'status.png'),width=Inches(6.7));d.add_paragraph('Figure: published states, current included IDs. Open cases remain in the share denominator and are excluded from closure-duration statistics.')
 d.add_page_break();d.add_heading('Interview plan and evidence limits',1)
 if event:
  for dim,g,m in groups:
   if dim=='local_route':d.add_paragraph(f"{g}: {m['n']} cases, {m['closed']} Closed and {m['open']} Open. Flooding and Sewage_back_up route to flow-obstruction review; remaining included subtypes route to maintenance/other. These labels organize interviews only.")
  d.add_paragraph(f"Scope comparison: initial Closed share {initial['closed_share']:.2%} ({initial['closed']}/{initial['n']}) and mean {initial['mean_days']:.2f} days (n={initial['duration_n']}); current share {s['closed_share']:.2%} and mean {s['mean_days']:.2f} days (n={s['duration_n']}). Both rise under range reselection. This cannot establish improvement, deterioration, or any causal reform effect; the Closed-only samples differ. Median remains {s['median_days']:g} day(s).")
 else:d.add_paragraph('Compare published status and the tail of closure intervals across categories and neighborhoods before selecting interview priorities. Differences can reflect case mix, logging and closure conventions; they do not identify agency performance.')
 d.add_paragraph('Ask queue supervisors how closure is recorded and whether a close event marks administrative completion or verified field work. Request timestamped assignment/first-contact/work-order evidence; these fields do not reconstruct handoffs. Interview a mix of short and long Closed cases and historically Open cases, rather than selecting only successes.')
 d.add_paragraph('Case 17723476 was requested 2024-01-02 and closed 2024-05-15: 134 calendar days. Review its work-order chronology before inferring a bottleneck. Ask data stewards about row update/load delays and historical categorization; original publication vintage and reclassification contributions are unknown.')
 d.add_paragraph('Closed is not satisfaction, verified repair, first response, clinical compliance or legal compliance. Open is the published historical state, not evidence of a current 2026 backlog. There is no incident/population denominator or customer survey, no causal intervention design and no full transition history. Do not rank service quality from these rates.')
 d.add_heading('Version and claim disposition',1)
 d.add_paragraph(('Retire the all-four-category result as a CURRENT claim; retain it only as an explicitly historical research scope. Update workbook Overview/Cases/Breakdowns, this report table and figure, and PDF together. Keep the archived draft unchanged. ' if event else 'This is the initial research version. ')+f"Exact resends: {len(dup)}; conflicting IDs: {len(conf)}. Repeated delivery of the same event is one business version. Same-ID conflicts retain both payloads and are quarantined, never silently overwritten.")
 d.add_heading('Sources and calculation',1);d.add_paragraph('San Francisco 311 / DataSF, 311 Cases (vw6y-z8j6), ODC PDDL 1.0, retrieved 2026-11-02. Source: input/official/requests_2024jan.csv and field_dictionary.json. Source facts are locally selected and analyzed; no city endorsement. Workbook Cases gives every source row; Basis and Scope history document interpretation and changes. Data_as_of values are historical 2024 rows; portal load is 2024-09-11. Full-dataset 2026 freshness does not certify each case today.')
 d.add_paragraph('Intervals use date(closed_date) minus date(requested_datetime) in calendar days; no timezone is invented. Same-day closure is zero, unclosed is missing. Only valid nonnegative Closed intervals enter mean/median. Published status share uses all included IDs, with unknown status separate. Category/subtype/agency detail is in workbook Breakdowns; route is a local research label.')
 d.save(out/'process_report.docx')
 (out/'calculation.json').write_text(json.dumps({'version':version,'event_ids':[event['event_id']] if event else [],'initial':initial,'current':s,'excluded':len(rows)-len(current),'duplicates':dup,'conflicts':conf,'groups':groups},indent=2))
 native(out/'response_analysis.xlsx',out/'workbook_native.json',pdf=out/'workbook_render.pdf');native(out/'process_report.docx',out/'report_native.json',pdf=out/'process_report.pdf')
 return s
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--input',type=Path,default=Path('/work/input'));p.add_argument('--out',type=Path,default=Path('/work/out'));a=p.parse_args();print(json.dumps(build(a.input,a.out)))
