#!/usr/bin/python3
"""Deterministic author reference; never present in public input."""
import argparse,csv,json,re,unicodedata,collections,html,shutil
from pathlib import Path
from docx import Document
from docx.shared import Inches,Pt
import cairosvg

def readcsv(p):
 with Path(p).open(newline='',encoding='utf-8-sig') as f:return list(csv.DictReader(f))
def writecsv(p,rows,fields=None):
 with Path(p).open('w',newline='',encoding='utf-8') as f:
  w=csv.DictWriter(f,fieldnames=fields or list(rows[0]));w.writeheader();w.writerows(rows)
def truth(v):return str(v).strip().lower() in ['1','true','yes']
def tokens(s):return set(re.findall(r'[^\W_]+',unicodedata.normalize('NFKC',s or '').casefold()))
def doi(s):
 return re.sub(r'^(?:https?://(?:dx\.)?doi\.org/|doi:)','',(s or '').strip(),flags=re.I).strip().casefold()
def select(inp,policy):
 groups=collections.defaultdict(list)
 for r in readcsv(inp/'hits.csv'):groups[r['id']].append(r)
 entities=collections.defaultdict(list)
 for ident,hits in groups.items():entities['doi:'+doi(hits[0]['doi']) if doi(hits[0]['doi']) else 'id:'+ident].extend(hits)
 result=[]
 for hits in entities.values():
  ids=sorted(set(h['id'] for h in hits),key=lambda s:int(s.rsplit('W',1)[-1]));r=next(h for h in hits if h['id']==ids[0]);ts=tokens(r['title']);why=[]
  if not r['title'] or not r['publication_year']:why.append('missing required metadata')
  year=int(r['publication_year']) if r['publication_year'] else None
  if year is None or not policy['years'][0]<=year<=policy['years'][1]:why.append('outside year window')
  if r['type'] not in policy['types']:why.append('publication type outside scope')
  if policy['exclude_retracted'] and truth(r['is_retracted']):why.append('retracted')
  if not ts.intersection(policy['recycling_tokens']):why.append('no literal recycling token')
  if not ts.intersection(policy['topic_tokens']):why.append('no current topic token')
  if ts.intersection(policy['exclude_tokens']):why.append('excluded title token')
  result.append({'id':ids[0],'doi':doi(r['doi']),'year':year,'type':r['type'],'title':r['title'],'included':int(not why),'reason':'; '.join(why) or 'current literal title/type/year policy satisfied','aliases':';'.join(ids),'hit_ids':';'.join(sorted(set(h['hit_id'] for h in hits)))})
 return sorted(result,key=lambda r:r['id'])

def render(inp,out,p,ledger,prior=None,alternate=False):
 out.mkdir(parents=True,exist_ok=True);writecsv(out/'ledger.csv',ledger)
 selected=[r for r in ledger if truth(r['included'])]
 counts=collections.Counter(int(r['year']) for r in selected);types=collections.Counter(r['type'] for r in selected)
 annual=[{'year':y,'count':counts[y]} for y in range(p['years'][0],p['years'][1]+1)]
 typed=[{'type':t,'count':types[t]} for t in p['types']]
 writecsv(out/'annual.csv',annual);writecsv(out/'type_counts.csv',typed)
 old=[];changes=[]
 if prior:
  old=readcsv(prior/'ledger.csv');oldmap={r['id']:truth(r['included']) for r in old}
  for r in ledger:
   before=oldmap.get(r['id'],False);now=truth(r['included'])
   if before or now:changes.append({'id':r['id'],'old_included':int(before),'new_included':int(now),'status':'retained' if before and now else 'added' if now else 'removed','reason':r['reason']})
  writecsv(out/'changes.csv',changes,['id','old_included','new_included','status','reason'])
 n=len(selected);ys=list(counts[y] for y in range(p['years'][0],p['years'][1]+1));diff=[b-a for a,b in zip(ys,ys[1:])];rates=[(b/a-1)*100 if a else None for a,b in zip(ys,ys[1:])]
 accent='#8b3e12' if alternate else '#176b87';width=1000;height=780
 parts=[f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" viewBox="0 0 {width} {height}">', '<rect width="1000" height="780" fill="white"/>','<g font-family="DejaVu Sans, sans-serif" fill="#16252f">']
 def text(x,y,t,size=15):parts.append(f'<text x="{x}" y="{y}" font-size="{size}">{html.escape(str(t))}</text>')
 text(50,36,f'Battery recycling title evidence | policy v{p["revision"]}',23)
 text(50,65,f'Frozen OpenAlex query union, screened records n={n}; not the whole field')
 text(50,90,p['label'],14);text(50,123,'A. Publication year / included unique records',18)
 m=max(ys+[1]);plotmax=((m+99)//100)*100
 for k in range(5):
  value=plotmax*k/4;y=365-200*k/4;parts.append(f'<path d="M90 {y} H950" stroke="#dddddd"/>');text(42,y+5,f'{value:g}',13)
 for i,r in enumerate(annual):
  x=125+i*115;h=200*r['count']/plotmax
  parts.append(f'<rect x="{x}" y="{365-h}" width="65" height="{h}" fill="{accent}"/>');text(x+6,354-h,r['count']);text(x+8,390,r['year'])
 text(50,440,'B. Publication-type evidence map (metadata classification)',18)
 max_type=max(types.values() or [1])
 for i,r in enumerate(typed):
  y=482+i*48;bar=620*r['count']/max_type
  text(50,y,r['type']);parts.append(f'<rect x="230" y="{y-20}" width="{bar}" height="26" fill="{accent}"/>');text(240+bar,y,r['count'])
 text(50,705,'Types include preprints and reviews: counts are not independent experiments.',14)
 text(50,734,'Source: input/raw results -> ledger.csv -> annual.csv / type_counts.csv',14)
 text(50,760,'Title matching gives leads for full-text verification; no performance or maturity inference.',13)
 parts+=['</g></svg>'];svg=''.join(parts);(out/'trends.svg').write_text(svg)
 cairosvg.svg2png(bytestring=svg.encode(),write_to=str(out/'trends.png'))
 d=Document();sec=d.sections[0];sec.header.paragraphs[0].text='R&D evidence desk | Frozen metadata review'
 d.styles['Normal'].font.name='DejaVu Sans';d.styles['Normal'].font.size=Pt(10)
 d.add_heading('Battery recycling: research-boundary review',0)
 d.add_paragraph(f'Current policy v{p["revision"]}: {p["label"]}. This is a constructed internal research commission using official OpenAlex metadata, not an OpenAlex policy change.')
 d.add_heading('Decision brief',1)
 d.add_paragraph(f'The screened frozen-query sample contains {n} unique records. The endpoints rise from {ys[0]} in {p["years"][0]} to {ys[-1]} in {p["years"][1]}, a change of {ys[-1]-ys[0]} records ({(ys[-1]/ys[0]-1)*100:.1f}%). '+('Counts increase in every year.' if all(v>0 for v in diff) else 'Counts do not increase in every year.'))
 d.add_paragraph('Annual absolute increments are '+', '.join(map(str,diff))+'. Year-on-year percentage changes are '+', '.join('undefined' if x is None else f'{x:.1f}%' for x in rates)+'. '+('Absolute increments increase at every transition.' if all(b>a for a,b in zip(diff,diff[1:])) else 'Absolute increments do not increase at every transition.')+' Neither an endpoint increase nor a high final count alone proves sustained acceleration. The choice between absolute and relative growth matters.')
 d.add_paragraph('These are descriptive counts within the union of three frozen discovery queries and the explicit local title/type rules. Complete retrieved pages do not establish complete field coverage. English title tokens, source indexing coverage, discovery search behavior, publication-year coding, preprints and reviews can all change this evidence map. No probability sample or exposure denominator is available. We cannot infer worldwide research output, industrial adoption, recycling yield, safety or commercial maturity from this metadata.')
 d.add_heading('Reproducible annual series',1)
 tab=d.add_table(rows=1,cols=2);tab.style='Light Shading Accent 1'
 for c,t in zip(tab.rows[0].cells,['year','count']):c.text=t
 for r in (reversed(annual) if alternate else annual):
  for c,t in zip(tab.add_row().cells,[r['year'],r['count']]):c.text=str(t)
 d.add_paragraph('Publication types: '+', '.join(f'{r["type"]}={r["count"]}' for r in typed)+'. These are metadata categories; neither title wording nor type alone certifies study quality or independence.')
 d.add_page_break();d.add_heading('Evidence atlas',1);d.add_picture(str(out/'trends.png'),width=Inches(6.3))
 if prior:
  d.add_page_break();d.add_heading('Disposition of the actual archived draft',1)
  oldn=sum(truth(r['included']) for r in old);adds=sum(not truth(r['old_included']) and truth(r['new_included']) for r in changes);removes=sum(truth(r['old_included']) and not truth(r['new_included']) for r in changes)
  d.add_paragraph(f'Trusted archived draft membership: {oldn}. Current: {n}. Added: {adds}; removed: {removes}; retained: {oldn-removes}. changes.csv compares actual saved IDs, not a reconstructed ideal draft. All current data, both chart panels and this independent brief have been refreshed. The archived draft remains historical.')
  added=[r for r in selected if not any(o['id']==r['id'] and truth(o['included']) for o in old)]
  contribution=collections.Counter(('both boundary and review restoration' if 'lithium' not in tokens(r['title']) and 'review' in tokens(r['title']) else 'boundary only' if 'lithium' not in tokens(r['title']) else 'review restoration only' if 'review' in tokens(r['title']) else 'other / draft correction') for r in added)
  d.add_paragraph('Added-record audit: '+', '.join(f'{k}: {v}' for k,v in sorted(contribution.items()))+'. Review restoration refers to the literal title word; it does not reclassify the official publication type.')
  olda={int(r['year']):int(float(r['count'])) for r in readcsv(prior/'annual.csv')}
  d.add_paragraph('The draft numerical series is superseded for the expanded scope. Its endpoint direction '+('is maintained' if (olda[max(olda)]>olda[min(olda)])==(ys[-1]>ys[0]) else 'changes')+' within the respective screened sets; the absolute counts and growth magnitudes are revised. A broader search is not evidence that the field itself grew between these two policy versions. The coverage and no-full-text limitations remain applicable.')
  pd=Document(prior/'brief.docx')
  for para in pd.paragraphs:
   if para.text.startswith(('The screened','Annual absolute','These are descriptive')):
    d.add_paragraph('Archived claim: '+para.text)
    d.add_paragraph('Disposition: numerical statements belong only to the archived scope; replace with the current series above. Recheck every claimed direction/acceleration against the displayed annual increments. General limitations remain warranted. Any draft claim beyond those data is unsupported; no industry conclusion is carried forward.')
 d.add_heading('Traceable leads and next research action',1)
 # Diverse publication types, with stable IDs, not recommendations of efficacy.
 leads=[]
 for typ in p['types']:
  candidates=sorted([r for r in selected if r['type']==typ],key=lambda r:(-int(r['year']),r['id']))
  if candidates:leads.append(candidates[0])
 for r in leads[:4]:
  d.add_paragraph(f'{r["id"]} | {r["year"]} | {r["type"]} | {r["title"]}. DOI: {r["doi"] or "not supplied"}. This title meets the literal rule and is a lead for checking the actual battery chemistry, feedstock and process in a later full-text review. It does not establish performance. Lineage: {r["hit_ids"]}.')
 d.add_paragraph('Recommendation: fund a targeted full-text verification pass across the identified publication types, then refine chemistry/process terms and test missed synonyms before allocating technical-development budget. Obtain lawful full-text access separately; metadata openness does not license article text. An equally defensible choice is to expand the discovery queries first if recall is the decision priority.')
 d.add_heading('Method and provenance',1)
 d.add_paragraph('Unicode NFKC/casefold token matching; exact local recycling/topic tokens; type/year and retraction gates; OpenAlex ID deduplication followed by normalized nonempty DOI grouping; smallest numeric W-id represents each group. Missing DOI does not justify title-only merges. Each ledger row preserves aliases and every original query hit. Counts use publication_year. See input/acquisition.json and original JSON results for acquisition time, response hash and field locators. No abstracts or full texts were supplied or consulted.')
 d.add_paragraph('Pipeline reads only the supplied input directory and delivered policy. Charts and document tables are generated from the same screened ledger. Historical drafts remain read-only. Scientific interpretation must be reviewed in addition to technical diagnostics.')
 d.save(out/'brief.docx')
 (out/'analysis_summary.json').write_text(json.dumps({'policy_revision':p['revision'],'n':n,'annual':annual,'types':typed,'increments':diff,'relative_growth_pct':rates,'change_counts':dict(collections.Counter(r['status'] for r in changes))},indent=2))
 (out/'README.md').write_text('Run: python pipeline.py --input-dir /work/input --output-dir NEW_DIR --policy /work/input/'+('update/' if prior else '')+'policy.json'+(' --prior-dir /work/collected/draft' if prior else '')+'\nDependencies: Python3, python-docx, CairoSVG (provided in image). All numeric tables are CSV, not spreadsheets with formulas. Native formula editing is not applicable. SVG and DOCX remain editable.\n')

def main():
 a=argparse.ArgumentParser();a.add_argument('--input-dir',type=Path,required=True);a.add_argument('--output-dir',type=Path,required=True);a.add_argument('--policy',type=Path,required=True);a.add_argument('--prior-dir',type=Path);args=a.parse_args();p=json.loads(args.policy.read_text())
 render(args.input_dir,args.output_dir,p,select(args.input_dir,p),args.prior_dir)
 me=Path(__file__)
 if me.resolve()!=(args.output_dir/'pipeline.py').resolve():shutil.copyfile(me,args.output_dir/'pipeline.py')
if __name__=='__main__':main()
