"""Offline native reference generator; not an Oracle lifecycle or Office recalculation."""
from pathlib import Path
import argparse, shutil, json, copy
from openpyxl import load_workbook
from openpyxl.styles import Alignment, Font, PatternFill
from openpyxl.chart import BarChart, Reference
from docx import Document
from docx.shared import Inches, Pt
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from PIL import Image, ImageDraw, ImageFont
ENTITY='The Hertz Corporation and subsidiaries (consolidated)'
ACC='0000047129-15-000009'
DECISIONS=[
{'id':'C01','metric':'Cash / Restricted cash','decision':'撤回金额替代与结案；保留(k)纠正抵销处理、无税前利润影响这一事实。',
'evidence':'2014 10-K Note2(k) p94叙述2013/2012现金与AP各减少19/9；余额表pp97–98（HTML332/333）现金调整−12/−5、受限现金+1/−6；现金流表pp101–104（336–339）期初现金−5/−13、期末−12/−5、受限现金变动−7/+4。',
'bridge':'现金净变动的本次调整：2013 = −12−(−5)=−7；2012 = −5−(−13)=+8，与三桥相符。受限现金2013两年末调整之差1−(−6)=7，与投资现金流调整−7符号相反且金额相符；此局部核对不证明19/9的银行账户映射完整。2012缺所选桥的2011受限余额分录，不能照抄2013关系强推。',
'limit':'19/9是叙述口径；既不能代替现金行−12/−5，也不能把受限现金存量+1/−6写成流量。共享AP行不是(k)单项。',
'action':'模拟财务分析员向公司财务/银行对账资料持有人索取2011年末至2013年末账户、未兑现支票、抵销权及受限分类与AP分录映射；收到按期初/期末及现金流分类可追溯的桥后才可关闭映射问题。现保持开放，不代记账。'},
{'id':'C02','metric':'Receivables / allowance / CFO','decision':'撤回“净应收调减=收款”和“回款改善已证实”；保留报表行调整事实，应收问题继续开放。',
'evidence':'Note2余额表pp97–98净应收1513→1397（−116）、1880→1787（−93）；2013余额引用a,b,c,d,e,g,j,m,r，2012为a,b,c,d,e,g,j,r。现金流pp101/103应收−60→−53（+7）、−163→−125（+38）；准备回加71→71（0）、52→58（+6），两组现金流行均为a,b,c,d,e,g,j,r。Note2(c–e,g) pp93–94说明估计、核销方法与拒付，非收款回执。',
'bridge':'仅以两年末净应收调整作2013简化变动：−116−(−93)=−23，反向为+23；实际应收现金流行调整+7，比该简化数少16。该16只是不同口径诊断差，不是可入账分录或已确认现金损失。',
'limit':'现金流营运资本标题明确扣除收购影响；净余额、准备回加和收款并不一一对应，引用还含不同事项。不能用−116/−93或+7/+38证明客户回款趋势。2012期初及逐事项桥不齐。',
'action':'模拟应收分析员向公司应收/合并编表人员索取2011–2013期初期末总额及准备、收款、核销、贷项、拒付、收购/汇率/重分类和调整字母映射。只有独立收款与账龄证据支持才恢复回款改善主张；否则保留限定的报表变动。'},
{'id':'C03','metric':'Accounts payable / Accrued liabilities','decision':'撤回(p)/(o)单项新增现金归因，ERP与积分负债问题不结案；保留其错误机制与报表合计行。',
'evidence':'余额表pp97–98：AP调整+53/+33，引用k,p / k,p,r；应计负债+67/+50，引用f,g,j,m,o,q,t / j,o,q,r。现金流pp101/103：AP+31/+18，引用k,p,r / k,r；应计负债+5/+10，引用o,q,r / o,r。Note2(p) p95为信用卡未开票费用及ERP应计错误，税前利润−19/−2；(o)为积分兑换率、成本账户、对账与过期系统问题，税前利润−1/−3。',
'bridge':'2013简化余额调整差：AP 53−33=20，对比现金流+31差11；应计67−50=17，对比现金流+5差−12。它们只是需解释的口径差，不能强行分别登记(p)/(o)现金分录。',
'limit':'2012 AP现金流引用不含p，也不能据此断言p在所有现金流行影响为零。税前利润数、余额数与间接法合计行不能互换；没有单字母现金拆分。',
'action':'模拟会计分析员向ERP/AP负责人及积分负债资料持有人索取期初期末应计、已付/未付费用、分录字母、现金/非现金和合并范围映射；对账和系统控制证据闭合后才能关闭对应调查。仍可保留两项整改优先级，不认定有新增现金收益。'},
{'id':'C04','metric':'CFI / CFF / Net income','decision':'撤回全额本次现金损失、新融资及全部舍入解释；保留三段桥及有界贷款列报解释，不据总差自动削减敞口。',
'evidence':'原2013 10-K pp73–74（115/116）与2014 Note2 pp101–104（336–339）；APR定义p90含此前修订及本期列报。2013 CFI −3838.9→−3919→−3930：前桥−80.1、本次−11、总差−91.1；CFF 105.1→185→185：前桥+79.9、本次0。2012 CFI −4726.9→−4740→−4734；CFF1595.3→1609→1608。',
'bridge':'以原报贷款−79.8/−13.2解释CFI前桥主要部分，剩余2013 −0.3、2012 +0.1；CFF相反列报后剩余+0.1/+0.5。也可采用新版整数贷款−80/−13并明确不同残差。2012净利润271.2→272的+0.8不由普通整数舍入单独证明。',
'limit':'三桥的前桥不是本次调整；没有完整未舍入重分类矩阵，不能保证残差全是舍入。Note2(t)还含养老金会计原则改变，不把整列一概称错误损失。',
'action':'模拟版本复核员向合并编表人员索取Original→APR未舍入矩阵、贷款收付分类与此前修订衔接。关闭“全额是本次错误”主张，保持未分配桥开放；是否调整信用敞口待真实偿债资料。'},
{'id':'C05','metric':'CFO / Net income / Available liquidity','decision':'保留两年CFO为正、2013高于2012；撤回411+861均可用于所有债务的推断。建议条件性维持现有监测频率并加列补证，未作评级。',
'evidence':'Note2 pp101/103：净利润394→350（−44）、272→217（−55），CFO3611→3615（+4）、2740→2743（+3）；折旧、递延税及营运资本抵销使方向不同。2013合并余额p83现金411、受限861；Note3 Cash and Cash Equivalents说明后者不供一般支出。MD&A pp64–66说明车队购售、融资需求与抵押借款基数；表283的2013/2012 CFO为3615/2743。',
'bridge':'2013 CFO+CFI=−315，2012=−1991，仅是两类净额，不是标准自由现金流；融资及汇率后净现金变化−130/−377。',
'limit':'MD&A当期叙述中回款时点、受限现金下降290和授信容量为2014比较/年末，不是2012/2013重述原因。2014 remaining capacity2297与borrowing-base availability1043有别，不能移作2013可用资金；管理层认为未来12个月足够是其看法，不是本研究担保。',
'action':'模拟信用经理先保留历史CFO趋势并维持原频率，增加专门补证：请公司财资提供相应历史时点债务到期、各资产池限制、未提且可动用额度和契约状态。若受限用途/滚续缺口或控制整改出现不利证据则升级；也接受现在有据升级核查，但不由公开现金桥唯一评级。'},
{'id':'C06','metric':'Net cash change / Closing cash','decision':'撤回“可直接发布”结论，修正memo摘要后方可提交；保留主簿正确滚动及原图数值。',
'evidence':'主簿Bridge按实体/年度/指标查找；Note2 pp102/104（337/339）及最终现金流pp88–89。2013净变动−130、期末411；2012净变动−377、期末541。旧memo541/217与918/None是错引指标，不是申报重述。',
'bridge':'2013：3615−3930+185+0=−130；541−130=411。2012：2743−4734+1608+6=−377；918−377=541。',
'limit':'勾稽证明算术关系，不保证文字摘要已同步或流动性安全；错误修正属于本地编辑修订，不能伪称新SEC更正。',
'action':'模拟会议秘书逐键回读三资源，核对图例和授权区后发布；无须为已有正确主簿数字重新造结论。原稿保留在输入版本。'}]
# Each tuple is an observed statement row, not a derived accounting entry.
STOCK_ROWS=[
(2013,'Cash and cash equivalents',423,-12,411,'k'),(2012,'Cash and cash equivalents',546,-5,541,'k'),
(2013,'Restricted cash and cash equivalents',860,1,861,'k'),(2012,'Restricted cash and cash equivalents',552,-6,546,'k'),
(2013,'Receivables, net',1513,-116,1397,'a,b,c,d,e,g,j,m,r'),(2012,'Receivables, net',1880,-93,1787,'a,b,c,d,e,g,j,r'),
(2013,'Accounts payable',968,53,1021,'k,p'),(2012,'Accounts payable',1003,33,1036,'k,p,r'),
(2013,'Accrued liabilities',1105,67,1172,'f,g,j,m,o,q,t'),(2012,'Accrued liabilities',1162,50,1212,'j,o,q,r')]
def style(ws,widths=None):
 ws.freeze_panes='A2';ws.auto_filter.ref=ws.dimensions
 for c in ws[1]:c.font=Font(bold=True,color='FFFFFF');c.fill=PatternFill('solid',fgColor='244562')
 for row in ws:
  for c in row:c.alignment=Alignment(vertical='top',wrap_text=True)
 for col in ws.columns:
  letter=col[0].column_letter;ws.column_dimensions[letter].width=(widths or {}).get(letter,26)
 ws.sheet_properties.pageSetUpPr.fitToPage=True
 ws.page_setup.orientation='landscape';ws.page_setup.paperSize=ws.PAPERSIZE_A3;ws.page_setup.fitToWidth=1;ws.page_setup.fitToHeight=0
 ws.print_title_rows='1:1'
def chart_png(path, key_values):
 im=Image.new('RGB',(1400,760),'white');dr=ImageDraw.Draw(im)
 candidates=[Path('/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf'),Path('/usr/share/fonts/truetype/liberation2/LiberationSans-Regular.ttf')]
 font=next((str(p) for p in candidates if p.exists()),None)
 f=lambda n:ImageFont.truetype(font,n) if font else ImageFont.load_default()
 dr.text((40,20),'The Hertz Corporation and subsidiaries | Consolidated',font=f(29),fill='#19364c')
 dr.text((40,65),'Closing cash | USD million | Three reporting versions',font=f(26),fill='black')
 colors=['#7792a6','#d3a145','#247b7b']; names=['Original (2013 10-K)','Note 2 baseline (2014 10-K)','Restated (2014 10-K)']
 for j,(c,n) in enumerate(zip(colors,names)):
  y=120+j*40;dr.rectangle((50,y,75,y+24),fill=c);dr.text((90,y-3),n,font=f(25),fill='black')
 for v in [0,200,400,600]:
  y=650-v*0.55;dr.line((100,y,1320,y),fill='#dddddd',width=2);dr.text((20,y-12),str(v),font=f(20),fill='black')
 for year,x0 in [(2012,320),(2013,880)]:
  vals=[key_values[(ENTITY,year,'Closing cash')][version] for version in ['original','baseline','restated']]
  for j,v in enumerate(vals):
   x=x0+j*95;y=650-v*0.55;dr.rectangle((x,y,x+75,650),fill=colors[j]);dr.text((x-4,y-32),str(v),font=f(23),fill='black')
  dr.text((x0+65,670),str(year)+'-12-31',font=f(26),fill='black')
 dr.text((40,720),'Original to baseline is not the current restatement adjustment.',font=f(23),fill='black');im.save(path)
def insert_par(anchor,text,style_name=None):
 p=OxmlElement('w:p');anchor.addprevious(p)
 from docx.text.paragraph import Paragraph
 para=Paragraph(p,anchor.getparent());para.text=text
 if style_name:
  pr=p.get_or_add_pPr();st=OxmlElement('w:pStyle');st.set(qn('w:val'),style_name.replace(' ',''));pr.append(st)
 return para

def build(inp,out,alternative=False):
 out.mkdir(parents=True,exist_ok=True)
 for name in ['research.xlsx','differences.xlsx']:shutil.copy2(inp/'project'/name,out/name)
 wb=load_workbook(out/'research.xlsx')
 key_values={}
 for row in list(wb['Bridge'].values)[1:]:
  year,metric,original,baseline,restated=row[:5]
  key_values[(ENTITY,int(year),metric)]={'original':original,'baseline':baseline,'restated':restated}
 # All existing substantive research preserved; correct the now-obsolete guide description.
 wb['Guide']['B11']='本次按公开授权续改，原稿保留在/work/input/project；主簿既有正确研究保留，主张处置见Claim_review，新增内容在memo授权区。'
 ws=wb.create_sheet('Stock_flow_evidence');ws.append(['Entity','Year-end','Metric','APR','Adjustment','Restated','Ref','Source / evidence limit'])
 for y,m,b,a,r,ref in STOCK_ROWS:ws.append([ENTITY,y,m,b,a,r,ref,f'{ACC} Note2 p{97 if y==2013 else 98}; HTML {332 if y==2013 else 333}; stock, not cash received'])
 style(ws,{'A':36,'C':34,'H':65})
 ws=wb.create_sheet('Claim_review');ws.append(['Claim','Entity','Period','Metric','Disposition','Evidence','Bridge / diagnostic residual','Limits','Action / owner / reopening condition'])
 for x in DECISIONS:ws.append([x['id'],ENTITY,'2012/2013; later evidence separately dated',x['metric'],x['decision'],x['evidence'],x['bridge'],x['limit'],x['action']])
 style(ws,{'A':10,'B':28,'C':23,'D':28,'E':48,'F':85,'G':80,'H':65,'I':85})
 for i in range(2,8):ws.row_dimensions[i].height=150
 # Retain chart content and editable object, improve labels/size within authorized chart area.
 ch=wb['Cash_chart']._charts[0];ch.width=25;ch.height=13;ch.legend.position='b';ch.title='Closing cash | Hertz Corp consolidated | USD million'
 if alternative:
  for row in wb['Bridge'].iter_rows(min_row=2,max_row=17):
   i=row[0].row
   for col,a,b in [('F','D','C'),('G','E','D'),('H','E','C')]:wb['Bridge'][f'{col}{i}']=f'=SUM({a}{i},-{b}{i})'
  wb['Protected_Context']['B5']='=SUM(B4,B4)'
  wb['Claim_review']['E6']='保留正CFO和同比上升；撤回资金无限可用推断。选择立即升级资料核查，但不作评级或认定违约。'
  wb['Claim_review']['I6']='模拟信用经理立即加开资料核查；理由为重述可靠性和用途限制尚未闭合，不是利润下修必然反转CFO。取得相应历史时点到期、授信与限制资料后决定是否回到原频率。'
 wb.save(out/'research.xlsx')
 df=load_workbook(out/'differences.xlsx')
 # Update the independent numeric resource by business key, not by relative row offsets.
 for old_sheet in df:
  headers={c.value:c.column for c in old_sheet[1]}
  if not {'Year','Metric','Original','Note2 baseline','Restated'}<=headers.keys():continue
  for rr in range(2,old_sheet.max_row+1):
   key=(ENTITY,int(old_sheet.cell(rr,headers['Year']).value),old_sheet.cell(rr,headers['Metric']).value)
   vals=key_values[key]
   for header,version in [('Original','original'),('Note2 baseline','baseline'),('Restated','restated')]:old_sheet.cell(rr,headers[header],vals[version])
 s=df.create_sheet('Claim_handoff');s.append(['Claim','Entity','Period','Metric','Disposition','Attribution boundary','Open action'])
 for x in DECISIONS:
  decision=wb['Claim_review'][f'E{int(x["id"][-2:])+1}'].value
  action=wb['Claim_review'][f'I{int(x["id"][-2:])+1}'].value
  s.append([x['id'],ENTITY,'2012/2013',x['metric'],decision,x['limit'],action])
 style(s,{'B':35,'D':35,'E':65,'F':80,'G':100})
 if alternative:
  s=df.worksheets[0];values=list(s.values);s.delete_rows(1,s.max_row)
  s.append(['合法替代：列序重排，原桥语义不变'])
  # Freeze numeric values from existing static sheet; existing difference formulas adjusted by constructing from source values.
  headers=list(values[0]);order=list(reversed(range(len(headers))));s.append([headers[i] for i in order])
  # Need recast references of bridge formulas in independent sheet via known values, retain formulas in new column locations.
  for vals in values[1:]:
   vals=list(vals)
   for k,v in enumerate(vals):
    if isinstance(v,str) and v.startswith('='):
     # Original sheet uses original/baseline/restated numeric columns C/D/E.
     if k==5: vals[k]=vals[3]-vals[2]
     elif k==6:vals[k]=vals[4]-vals[3]
     elif k==7:vals[k]=vals[4]-vals[2]
   s.append([vals[i] for i in order])
 df.save(out/'differences.xlsx')
 d=Document(inp/'project/memo.docx');body=d._element.body
 # Preserve title/protected paragraphs and both authorized section headings; replace only their contents.
 mode=False
 for el in list(body):
  if el.tag==qn('w:sectPr'):continue
  txt=''.join(el.itertext()) if el.tag!=qn('w:p') else ''.join(el.xpath('.//w:t/text()'))
  if txt.startswith('【可编辑】'):mode=True;continue
  if txt.startswith('【保护】'):mode=False;continue
  if mode:body.remove(el)
 sec2=next(p._p for p in d.paragraphs if p.text=='【可编辑】信用监测待办')
 end=next(p._p for p in d.paragraphs if p.text=='【保护】发布约束')
 insert_par(sec2,'修订会议稿｜constructed｜2015-07-16。The Hertz Corporation及子公司合并；2012/2013年度；金额USD million。')
 insert_par(sec2,'新申报是FY2014 Form 10-K，0000047129-15-000009，2015-07-16，不是10-K/A；原报为FY2013 Form 10-K，0000047129-14-000005，2014-03-31。Note2 APR含此前修订及本期列报，不能等同原报。')
 insert_par(sec2,'最终重述摘要。来源：新申报Note2 pp101–104及合并现金流pp88–89。按主体/年度/指标定位，纠正前任摘要错位；主簿原有正确三段桥继续有效。')
 t=d.add_table(rows=1,cols=7);t.style='Table Grid'
 headers=['Year','CFO','CFI','CFF','Net change','Closing cash','Version']
 for c,v in zip(t.rows[0].cells,headers):c.text=v
 summary_metrics=['Operating cash flow','Investing cash flow','Financing cash flow','Net cash change','Closing cash']
 for year in [2013,2012]:
  vals=[year]+[key_values[(ENTITY,year,m)]['restated'] for m in summary_metrics]+['Restated / '+ACC]
  for c,v in zip(t.add_row().cells,vals):c.text=str(v)
 for row in t.rows:
  prop=row._tr.get_or_add_trPr();prop.append(OxmlElement('w:cantSplit'))
  for cell in row.cells:
   for p in cell.paragraphs:
    for run in p.runs:run.font.size=Pt(9)
 sec2.addprevious(t._tbl)
 chart_png(out/'cash_versions.png',key_values)
 p=d.add_paragraph();p.add_run().add_picture(str(out/'cash_versions.png'),width=Inches(6.5));sec2.addprevious(p._p)
 insert_par(sec2,'图为当前现金三版本快照；原生可编辑图及链接数据保留在research.xlsx / Cash_chart。Original→APR和APR→Restated含义不同。')
 for x in DECISIONS:
  idx=int(x['id'][-2:])+1
  insert_par(end,x['id']+'｜'+x['metric'],'Heading 2')
  insert_par(end,'处置：'+wb['Claim_review'][f'E{idx}'].value)
  for k,label in [('evidence','证据'),('bridge','核对'),('limit','限制')]:insert_par(end,label+'：'+x[k])
  insert_par(end,'下一步：'+wb['Claim_review'][f'I{idx}'].value)
 insert_par(end,'Q1–Q4会议结论：旧稿先修订再发布；CFO历史趋势保留，资金可用性及单事项归因未闭合；开放项目按上述角色推进，所有拟索取资料仍为未知。本文件不保证偿债，不作唯一评级。')
 for sec in d.sections:
  sec.left_margin=sec.right_margin=Inches(.7);sec.top_margin=sec.bottom_margin=Inches(.65)
 d.styles['Normal'].font.size=Pt(10)
 for p in d.paragraphs:
  p.paragraph_format.space_after=Pt(5)
 d.save(out/'memo.docx')
 # Apply layout after all semantic cross-resource updates.
 from layout import apply
 for name in ['research.xlsx','differences.xlsx']:
  book=load_workbook(out/name);apply(book);book.save(out/name)
 (out/'generation_status.json').write_text(json.dumps({'kind':'offline_native_generation','office_reopen':'pending','office_recalculation':'pending','visual_review':'pending','oracle_lifecycle':'not_run','strict_pass':None},indent=2))
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--input',type=Path,default=Path('/work/input'));p.add_argument('--out',type=Path,default=Path('/work/out'));p.add_argument('--alternative',action='store_true');a=p.parse_args();build(a.input,a.out,a.alternative)
