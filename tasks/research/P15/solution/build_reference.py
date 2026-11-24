"""P15 v3 author local reference: explicit component formula bridges."""
from pathlib import Path
import argparse,csv,json,shutil
from openpyxl import Workbook
from openpyxl.styles import Font,PatternFill,Alignment
from openpyxl.utils import get_column_letter

def style(w):
 for s in w:
  s.freeze_panes='B2';s.sheet_view.showGridLines=False
  s.sheet_properties.pageSetUpPr.fitToPage=True;s.page_setup.orientation='landscape';s.page_setup.paperSize=s.PAPERSIZE_A3;s.page_setup.fitToWidth=1;s.page_setup.fitToHeight=0
  s.print_title_rows='1:1';s.print_area=s.dimensions;s.row_dimensions[1].height=48
  s.oddFooter.center.text='P15 | GBP million unless stated | author analysis, no official endorsement'
  for c in s[1]:c.font=Font(name='Liberation Sans',size=11,bold=True,color='FFFFFF');c.fill=PatternFill('solid',fgColor='17365D');c.alignment=Alignment(wrap_text=True,vertical='center')
  for row in s.iter_rows(min_row=2):
   s.row_dimensions[row[0].row].height=62 if s.title!='Method' else 64
   for c in row:
    c.font=Font(name='Liberation Sans',size=11,color='156082' if c.data_type=='f' else '222222');c.alignment=Alignment(wrap_text=True,vertical='center')
    if isinstance(c.value,(float,int)) or c.data_type=='f':c.number_format='#,##0.000;[Red](#,##0.000);0.000'
  widths=[24,43,20,19,19,60,55] if s.title=='Facts' else [36,23,22,76]
  if s.title=='Method':widths=[27,130]
  for i in range(1,s.max_column+1):s.column_dimensions[get_column_letter(i)].width=widths[min(i-1,len(widths)-1)]

def main():
 ap=argparse.ArgumentParser();ap.add_argument('--input',required=True);ap.add_argument('--out',required=True);a=ap.parse_args();out=Path(a.out);out.mkdir(parents=True,exist_ok=True)
 rows=list(csv.DictReader(open(Path(a.input)/'disclosures.csv')));w=Workbook();f=w.active;f.title='Facts';f.append(['ID','Disclosed measure','Period / status','Original disclosed GBPm','Current input GBPm','Original source locator','Scope / precision'])
 loc={}
 for r in rows:
  f.append([r['id'],r['label'],r['period'],float(r['value_GBPm']),float(r['value_GBPm']),r['source'],r['scope']]);loc[r['id']]=f'Facts!E{f.max_row}'
 m=w.create_sheet('Findings');m.append(['Research measure','Current calculated result','Unit','Interpretation and source'])
 bind={}
 def add(k,label,formula,note,unit='GBPm'):
  m.append([label,formula,unit,note]);bind[k]={'sheet':m.title,'cell':f'B{m.max_row}','label':label,'unit':unit,'source':note}
 def cp(k):return '=IF(COUNT('+loc[k]+')=1,'+loc[k]+',"")'
 def sumf(keys):
  s=','.join(loc[k] for k in keys);return f'=IF(COUNT({s})={len(keys)},SUM({s}),"")'
 def c(k):return "'Findings'!"+bind[k]['cell']
 def calc(keys,expr):return '=IF(COUNT('+','.join(c(k) for k in keys)+')='+str(len(keys))+','+expr+',"")'
 def diff(k,label,a,b,note):add(k,label,calc([a,b],c(a)+'-'+c(b)),note)
 def ratio(k,label,a,b,note):add(k,label,'=IF(AND(COUNT('+c(a)+','+c(b)+')=2,'+c(b)+'>0),'+c(a)+'/'+c(b)+'-1,"")',note,'fraction')
 add('capital_base','Rebuilt 2015–16 Capital DEL',sumf(['bis_cap','decc_cap','cap_mog']),'BIS original + BEIS re-presented DECC + MoG/policy; Note27 PDF210')
 add('cap_control','Published restated Capital DEL',cp('cap_control'),'BEIS Note27 PDF210; preserved source control')
 diff('capital_bridge_gap','Capital bridge minus control','capital_base','cap_control','Zero checks only arithmetic, not causal new investment')
 add('capital_current','Current 2016–17 Capital DEL',cp('cap_now'),'Financial Review PDF36; original 10835, editable scenario separate')
 diff('capital_change','Capital DEL year-on-year change','capital_current','capital_base','GBPm; Financial Review rounded basis')
 ratio('capital_growth','Capital DEL year-on-year ratio','capital_current','capital_base','Budget category; R&D not restated in 2015–16 SoPS')
 add('rd_approx','Approximate R&D explanation',cp('rd_approx'),'Financial Review PDF35: about GBP5.4bn')
 diff('remaining','Unallocated after approximate R&D','capital_change','rd_approx','Approximate diagnostic balance; NOT identified new investment')
 add('net_base','Rebuilt 2015–16 group net expenditure',sumf(['bis_net','decc_net','net_mog','net_boundary','net_prior']),'Note27 PDF210; all adjustment categories kept separate')
 add('net_control','Published group net expenditure control',cp('net_control'),'SoCNE PDF120 / Note27 PDF210')
 diff('net_bridge_gap','Net expenditure bridge minus control','net_base','net_control','Net expenditure, not comprehensive or operating expenditure')
 add('named_sum','Four named function transfers',sumf(['education','trade','offender','shareholder']),'Note27 PDF208–209; net expenditure effects only')
 add('net_mog','MoG and policy aggregate',cp('net_mog'),'Note27 PDF210; aggregate includes policy alignment')
 diff('mog_unallocated','Aggregate minus named functions','net_mog','named_sum','Do not assign cause or assert rounding-only')
 add('net_current','2016–17 group net expenditure',cp('net_now'),'SoCNE PDF120; includes discontinuing operations')
 diff('net_change','Accounting net expenditure change','net_current','net_base','Separate from Capital DEL change; no service-output causal claim')
 ratio('net_growth','Accounting net expenditure ratio','net_current','net_base','Not a capital investment growth rate')
 for k in ['sops_cap_old','sops_cap_now','annex_cap_old','annex_cap_now']:add(k,k.replace('_',' '),cp(k),'SoPS PDF99 versus Annex Table1 PDF252; definition notes PDF254')
 ratio('sops_growth','Precise SoPS Capital DEL change','sops_cap_now','sops_cap_old','Original GBP000 precision; compare to rounded review ratio')
 ratio('annex_growth','Annex Table1 descriptive change','annex_cap_now','annex_cap_old','R&D reclassified across years; other restatement incomplete; not unique true growth')
 for suff in ['old','now']:
  keys=[r['id'] for r in rows if r['id'].startswith('s2_') and r['id'].endswith('_'+suff) and not r['id'].startswith('s2_control')]
  add('sops2_'+suff,'SoPS2 reconstructed net expenditure '+suff,sumf(keys),'All signed items in BEIS PDF107; GBP000 converted to GBPm')
  add('sops2_control_'+suff,'SoPS2 published net expenditure '+suff,cp('s2_control_'+suff),'BEIS PDF107; preserve precise source control')
  diff('sops2_gap_'+suff,'SoPS2 bridge residual '+suff,'sops2_'+suff,'sops2_control_'+suff,'Full budget-to-accounting bridge; no plug')
 add('rd_accounting_net','Net R&D add-back in SoPS2',sumf(['s2_rd_cost_now','s2_rd_income_now']),'6190.998 costs less 342.822 income; not interchangeable with about 5400 capital explanation')
 method=w.create_sheet('Method');method.append(['Topic','Research method / decision boundary'])
 for row in [
 ('Versions','BIS original obtained; DECC original unavailable. DECC inputs are BEIS re-presented columns only. Current corrected BEIS PDF and genuine slips do not reconstruct the missing earlier PDF.'),
 ('Merger','Note1.5: BEIS created 14 July 2016, transfer-by-merger accounts span 1 April 2016 to 31 March 2017 and restate prior balances; do not annualise a partial year.'),
 ('Capital decision','Retain a qualified statement about the budget category increasing about 122%; do not certify new service investment doubling. About 5400 is a classification explanation.'),
 ('Unallocated','553 is approximate after approximate 5400; -3 is aggregate minus four named functions. Neither identifies a causal allocation. Other narrative increases not proven disjoint; do not blindly add.'),
 ('Accounting','SoPS is parliamentary budget outturn, SoCNE is accounting net expenditure. Capital in budgets may be expense in accounts. Full SoPS2 bridge prevents confusing the two.'),
 ('Annex','Annex Table1 reclassifies R&D for all years but does not incorporate all 2015–16 SoCNE restatements. Its descriptive rate is useful only with this limitation.'),
 ('Protection','Original disclosed column D and source labels remain fixed during current-input edits in E. Independent report reads current native formula caches; refresh never rebuilds CSV.'),
 ('Next evidence','Ask finance for disjoint R&D/innovation/GIB/BBB/NDA reconciliation, consistent prior-year budget classification, detailed MoG and policy bridge and source/vintage confirmation for DECC; retain unknowns meanwhile.'),
 ('Rights','Contains public sector information licensed under the Open Government Licence v3.0. BIS/BEIS selected financial content; author calculations and layout, no endorsement.')]:method.append(row)
 style(w)
 for k,b in bind.items():
  if b['unit']=='fraction':m[b['cell']].number_format='0.0%'
 w.save(out/'bridge.xlsx')
 config={'variant':'reference','unit_scale':1,'bindings':bind,'input_cells':{k:{'sheet':'Facts','cell':v.split('!')[1]} for k,v in loc.items()},'disclosed_column':'D','original_capital':10835,'protected_method':'Method'}
 (out/'bindings.json').write_text(json.dumps(config,ensure_ascii=False,indent=2))
 for n in ['refresh.py','native_office.py']:shutil.copyfile(Path(__file__).with_name(n),out/n)
 (out/'handoff.md').write_text('''# 同事交接
原披露在Facts!D，当前可编辑输入在E；来源在F/G。查看bindings.json中cap_now的实际输入位置和每项输出位置。单位为百万英镑。请编辑当前值，原生重算保存关闭重开，再运行 `python refresh.py --workbook bridge.xlsx --output-dir refreshed`；脚本仅读当前簿并生成独立简报，不读取CSV、不覆盖簿。需要本目录bindings.json及native_office.py。当前输入与原披露不一致时报告标为编辑情景；清空则相关结果不可计算。改布局需更新绑定。
公式可编辑；应保持原披露D、来源和Method内容。Report中的坐标来自绑定，并非固定表名。原始年报/更正单只支持明示事实；更广的政策、产出或新增投入判断需补证。刷新数值和限定不能代替财务同事审查新的业务假设。
''')
 print('built reference',len(rows),len(bind))
if __name__=='__main__':main()
