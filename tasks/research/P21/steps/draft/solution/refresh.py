#!/usr/bin/python3
"""A workbook-led handoff: no raw JSON is read by this refresh command."""
from pathlib import Path
import argparse,csv,shutil,json,html,math
from openpyxl import load_workbook
from docx import Document
from docx.shared import Inches,Pt
import cairosvg
from native import operate
FIELDS=['geo','metric','start','end','delta_pp','relative_pct','rank']
def rows(path):
 w=load_workbook(path,data_only=True);result=[]
 for s in w:
  h=None
  for cells in s.iter_rows():
   v=[c.value for c in cells]
   if set(FIELDS)<=set(v):h=v;continue
   if h is None:continue
   r=dict(zip(h,v))
   if r.get('geo') in ['DE','ES','FR','IT']:
    for k in FIELDS[2:]:
     if not isinstance(r.get(k),(int,float)):r[k]=None
     elif k!='rank' and '%' in cells[h.index(k)].number_format:r[k]*=100
    result.append(r)
 return w,result

def render(workbook,out):
 out=Path(out);out.mkdir(parents=True,exist_ok=True)
 scratch=out/'native';scratch.mkdir(exist_ok=True)
 target=out/'indicators.xlsx'
 # A separate temporary input permits same-directory refresh without clobbering the active source.
 tmp=scratch/'input.xlsx';shutil.copyfile(workbook,tmp)
 operate(tmp,target,pdf=scratch/'indicators.pdf',log=scratch/'recalculate.json')
 tmp.unlink()
 w,allrows=rows(target);settings={r[0]:r[1] for r in w['Settings'].iter_rows(values_only=True) if r[0]}
 metric=settings['current_metric'];version=settings['version'];choice=settings.get('decision','conditional');current=[r for r in allrows if r['metric']==metric]
 with (out/'comparison.csv').open('w') as f:
  writer=csv.DictWriter(f,fieldnames=FIELDS);writer.writeheader();writer.writerows({k:r.get(k) for k in FIELDS} for r in allrows)
 valid=[r for r in current if r['delta_pp'] is not None];valid.sort(key=lambda r:(-r['delta_pp'],r['geo']))
 # SVG is an inspectable chart derivative, regenerated from current workbook values.
 svg=['<svg xmlns="http://www.w3.org/2000/svg" width="820" height="340" viewBox="0 0 820 340">','<rect width="820" height="340" fill="white"/>',f'<text x="24" y="32" font-family="DejaVu Sans" font-size="18">{metric} | 2018–2024 change (percentage points)</text>']
 maxv=max([abs(r['delta_pp']) for r in valid]+[1]);scale=245/maxv
 svg.append('<line x1="385" y1="50" x2="385" y2="290" stroke="#555"/><text x="380" y="307" font-size="12">0</text>')
 for i,r in enumerate(sorted(current,key=lambda x:x['geo'])):
  y=65+i*60;v=r['delta_pp'];svg.append(f'<text x="24" y="{y+20}" font-family="DejaVu Sans" font-size="16">{r["geo"]}</text>')
  if v is not None:
   svg.append(f'<rect x="{385+min(v,0)*scale:.3f}" y="{y}" width="{abs(v)*scale:.3f}" height="28" fill="#28736e"/><text x="{395+max(v,0)*scale:.3f}" y="{y+20}" font-family="DejaVu Sans" font-size="16">{v:.3f} pp</text>')
  else:svg.append(f'<text x="120" y="{y+20}" font-family="DejaVu Sans" font-size="16">Not comparable: missing endpoint</text>')
 svg.append('<text x="24" y="325" font-family="DejaVu Sans" font-size="13">Source: Eurostat frozen nrg_ind_ren; descriptive comparison, RED I / RED II break.</text></svg>')
 (out/'comparison.svg').write_text('\n'.join(svg));cairosvg.svg2png(bytestring='\n'.join(svg).encode(),write_to=str(out/'comparison.png'))
 d=Document();sec=d.sections[0];sec.header.paragraphs[0].text='Internal research • Eurostat frozen statistics • constructed commission'
 d.styles['Normal'].font.name='DejaVu Sans';d.styles['Normal'].font.size=Pt(10)
 d.add_heading(f'{version} — Renewable energy policy research',0)
 label='overall renewable energy share' if metric=='REN' else 'renewable energy in heating and cooling'
 d.add_paragraph(f'Current scope: {label} ({metric}); DE, ES, FR, IT; 2018 and 2024; percentages (PC). This note describes the frozen snapshot, not the latest release.')
 groups=[]
 for r in valid:
  if groups and math.isclose(r['delta_pp'],groups[-1][0]['delta_pp'],rel_tol=0,abs_tol=1e-9):groups[-1].append(r)
  else:groups.append([r])
 order=' > '.join(' = '.join(r['geo'] for r in group) for group in groups) or 'No comparable countries'
 d.add_paragraph('Observed change ranking among countries with both endpoints: '+order+'. '+('Countries without both endpoints are excluded from change ranking. ' if len(valid)<4 else '')+'The ranking uses percentage points; relative percentage change is reported separately.')
 if valid:
  lead=valid[0];lead_names=' and '.join(r['geo'] for r in groups[0]);lead_verb='share' if len(groups[0])>1 else 'has';lead_case='are joint conditional case-study leads' if len(groups[0])>1 else 'is a conditional case-study lead'
  if choice=='defer':d.add_paragraph(f'{lead_names} {lead_verb} the largest observed increase ({lead["delta_pp"]:.3f} pp), but we defer country selection until project costs, heat demand, infrastructure and policy evidence are available. A statistical ranking alone does not identify the best investment.')
  else:d.add_paragraph(f'{lead_names} {lead_verb} the largest observed increase ({lead["delta_pp"]:.3f} pp) and {lead_case} on this descriptive criterion. This is not a causal policy effectiveness estimate or a recommendation to invest. Obtain costs, demand and policy implementation evidence before selecting projects.')
 d.add_picture(str(out/'comparison.png'),width=Inches(6.1))
 t=d.add_table(rows=1,cols=7);t.style='Light Shading Accent 1'
 headers=['geo','metric','start','end','delta_pp','relative_pct','rank']
 for c,v in zip(t.rows[0].cells,headers):c.text=v
 for r in sorted(current,key=lambda x:x['geo']):
  for c,k in zip(t.add_row().cells,headers):
   v=r.get(k);c.text='Missing / not comparable' if v is None else (f'{v:.3f}' if isinstance(v,(float,int)) and k!='rank' else str(v))
 d.add_paragraph('Start/end are % shares; delta_pp = end − start (percentage points); relative_pct = (end/start − 1) × 100 (%). Blank endpoints are not zeros. Competition ranks allow ties. Share levels and increases answer different questions; neither proves investment returns.')
 d.add_heading('Evidence and interpretation',1)
 d.add_paragraph('REN is the published overall indicator. Sector shares have different coverage and denominators, including the electricity and heating/cooling consumption definitions. Their unweighted average is not REN; this extract does not provide the weights needed to reconstruct the overall share. Use published REN for that question.')
 d.add_paragraph('Eurostat Renewable energy statistics, Data sources (methodology_v2.txt M1/M3): 2020/2021 separates RED I and RED II; sustainability reporting criteria also changed. The endpoint difference is a descriptive calculation across a methodological break; it is not a harmonised causal estimate. The frozen JSON metadata specifies percentage units and annual observations (M6). Statistical facts and this constructed research commission are separate.')
 if metric!='REN':
  d.add_heading('Waste heat and district heating: scope checks',1)
  for m in ['REN_HEAT_CL_WHC','REN_WHC_DHEAT_DCL']:
   group=[r for r in allrows if r['metric']==m];known=', '.join(f'{r["geo"]} {r["end"]:.3f}%' for r in group if r['end'] is not None);missing=', '.join(r['geo'] for r in group if r['end'] is None)
   d.add_paragraph(f'{m}: known 2024 observations: {known or "none"}; 2024 missing: {missing or "none"}. All four 2018 endpoints are missing in this snapshot, so no 2018–2024 change or change ranking is supported. No substitute series or zero imputation is used.')
  es_district=next(r for r in allrows if r['geo']=='ES' and r['metric']=='REN_WHC_DHEAT_DCL')['end']
  es_national=next(r for r in allrows if r['geo']=='ES' and r['metric']=='REN_HEAT_CL')['end']
  fmt=lambda v: 'missing' if v is None else f'{v:.3f}%'
  d.add_paragraph(f'Spain’s district heating/cooling observation is {fmt(es_district)} for 2024 REN_WHC_DHEAT_DCL, covering renewable energy and waste heat/cold in district heating/cooling. It is not the national renewable-only heating/cooling share. The national REN_HEAT_CL value is {fmt(es_national)} in the current workbook. The two indicators cannot be spliced into one trend, and the district share supplies no standalone investment case. Ask for coverage, denominators, district-network scale and project evidence before drawing a local investment conclusion.')
  d.add_paragraph('The current heating/cooling scope supersedes the V1 overall-scope recommendation for this meeting. Historical overall statistics may remain valid as background; see correction.md and the controller-protected V1 archive. The local scope feedback did not revise Eurostat observations.')
 d.add_paragraph('Provenance: Eurostat, nrg_ind_ren, updated 2026-09-15T23:00:00+0200; A/PC; geo, nrg_bal and time locate each cell. Workbook contains raw indices and status flags. Methodology_v2.txt maps claims to the saved official source quotations; the superseded legacy excerpt is not evidence for this version. Eurostat is not responsible for our transformations or interpretation.')
 d.save(out/'brief.docx');operate(out/'brief.docx',pdf=out/'brief.pdf',log=scratch/'writer_open.json')
 return current
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--workbook',required=True);p.add_argument('--output-dir',required=True);a=p.parse_args();render(Path(a.workbook),Path(a.output_dir))
