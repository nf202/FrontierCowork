from pathlib import Path
import argparse,json,calendar,collections
from datetime import date
from openpyxl import load_workbook
from openpyxl.styles import Alignment,Font,PatternFill

def complete(inp,out):
 w=load_workbook(inp/'handoff.xlsx');rows=json.loads((inp/'crossref_sample.json').read_text())['message']['items']
 ws=w['Screening']; counts=collections.Counter();changed=[]
 for i,r in enumerate(rows,2):
  p=r.get('published-print',{}).get('date-parts',[[]])[0]
  if not p:lo=hi=None; precision='missing';status='missing';reason='指定纸本字段缺失；不能用published补齐；需纸本卷期证据。'
  else:
   y=p[0];m=p[1] if len(p)>1 else 1
   lo=date(y,m,p[2] if len(p)>2 else 1)
   hi=date(y,12,31) if len(p)==1 else date(y,m,calendar.monthrange(y,m)[1]) if len(p)==2 else lo
   precision={1:'year',2:'month',3:'day'}[len(p)]
   status='excluded' if hi<date(2024,5,15) or lo>date(2024,11,15) else 'confirmed' if lo>=date(2024,5,15) and hi<=date(2024,11,15) else 'possible'
   reason={'excluded':'区间与当前窗口不相交。','confirmed':'整个可能日期区间都在当前窗口内；非全文纳入结论。','possible':'与窗口部分相交；需更细的纸本日期才能定去留。'}[status]
  values=[r['DOI'].strip().lower(),'published-print',json.dumps(p),precision,lo.isoformat() if lo else None,hi.isoformat() if hi else None,status,f'crossref_sample.json / message.items[{i-2}] / DOI={r["DOI"]} / published-print.date-parts[0]',reason]
  for j,v in enumerate(values,1):ws.cell(i,j).value=v
  counts[status]+=1
  old='confirmed' if r['published']['date-parts'][0][0]==2024 else 'excluded'
  if old!=status:changed.append([r['DOI'].lower(),old,status,'旧：published整年预览；现：B2纸本/编辑窗'])
 w['Summary']['B7']='B2；published-print；2024-05-15 至 2024-11-15（含端点）'
 ws=w['Decision'];ws.delete_rows(2,ws.max_row)
 for r in [
 ['当前口径','published-print；闭窗口2024-05-15—2024-11-15。','signed_plan_B2.md B2.2–B2.3；handover.md','B2已签批，覆盖A的未签简写；无需等待新的回复。'],
 ['区间解释','年/月的起止日只是可能日期的界限，不能称实际发表日。','signed_plan_B2.md B2.3','缺纸本字段保留missing，未知数量仍在100条分母内。'],
 ['历史N02与编辑批注','10.1029/2024jd041037：published是11月3日；print是11月16日，后者在窗口外。','SourceRows 第65行；原JSON item 63；B2.2','旧预览confirmed改为excluded；没有拿11月3日回填纸本。'],
 ['历史N03及DOI批注','10.23977/erej.2024.080102与10.23977/erej.2023.080102均只有纸本年2024。','SourceRows 第78、79行；原JSON items 76、77','全年区间部分重叠，为possible；不按DOI猜年份或补1月1日。'],
 ['可用数量',f'confirmed={counts["confirmed"]}；possible={counts["possible"]}；excluded={counts["excluded"]}；missing={counts["missing"]}，合计100。','Screening；Summary','在现行纸本口径下，可确定在窗内的只有confirmed；possible须细化日期，missing须先补纸本字段。'],
 ['补证影响',f'仅考虑已有纸本区间，潜在在窗内数为{counts["confirmed"]}至{counts["confirmed"]+counts["possible"]}；若全部missing另取得在窗内的纸本证据，最大可到{counts["confirmed"]+counts["possible"]+counts["missing"]}。','Screening四类；B2.4','这些是条件界限，不是概率、预测或已新增文献；优先核边界月与年粒度，再查纸本缺项。'],
 ['未批准扩展','是否纳入纯网络材料尚未批准；当前不改变字段。','signed_plan_B2.md B2.4','若编辑批准，需要明确网络字段及同窗规则后另做情景；不能把全部19条missing直接纳入。'],
 ['研究边界','这是固定查询100条的日期证据更新，不是城市热文献全集或最终综述纳入清单。','handover.md；signed_plan_B2.md B2.1/B2.4；metadata_rights_excerpt.txt','不据数量推断增长或研究质量；尚未核主题/全文；metadata开放与论文全文版权独立。'],
 ['续改记录',f'已完成Screening 100条，更新Summary；相对DraftArchive有{len(changed)}条状态改变，见Changes。','HandoffNotes保留；Changes','SourceRows、FieldAudit、HandoffNotes、DraftArchive及原批注不改写；历史问题答复在本页。']]:ws.append(r)
 ws=w.create_sheet('Changes');ws.append(['doi','old_status','current_status','basis'])
 for r in changed:ws.append(r)
 for name in ['Screening','Summary','Decision','Changes']:
  ws=w[name];ws.freeze_panes='A2';ws.auto_filter.ref=ws.dimensions
  for c in ws[1]:c.fill=PatternFill('solid',fgColor='24465B');c.font=Font(name='Noto Sans CJK SC',color='FFFFFF',bold=True)
  for row in list(ws)[1:]:
   ws.row_dimensions[row[0].row].height=85 if name=='Decision' else 54 if name=='Screening' else 38
   for c in row:c.alignment=Alignment(wrap_text=True,vertical='top');c.font=Font(name='Noto Sans CJK SC',size=10)
  ws.sheet_properties.pageSetUpPr.fitToPage=True;ws.page_setup.orientation='landscape';ws.page_setup.paperSize=ws.PAPERSIZE_A3;ws.page_setup.fitToWidth=1;ws.page_setup.fitToHeight=0;ws.print_title_rows='1:1'
 w['Decision'].column_dimensions['A'].width=23;w['Decision'].column_dimensions['B'].width=65;w['Decision'].column_dimensions['C'].width=50;w['Decision'].column_dimensions['D'].width=65
 for col,width in [('A',43),('B',20),('C',20),('D',60)]:w['Changes'].column_dimensions[col].width=width
 w['Summary'].column_dimensions['B'].width=85
 out.mkdir(parents=True,exist_ok=True);w.save(out/'evidence.xlsx')
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--input-dir',type=Path,default=Path('/work/input'));p.add_argument('--output-dir',type=Path,default=Path('/work/out'));a=p.parse_args();complete(a.input_dir,a.output_dir)
