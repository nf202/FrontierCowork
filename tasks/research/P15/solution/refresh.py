"""Read the supplied current native workbook; never import or overwrite CSV/input cells."""
from pathlib import Path
import argparse,json,math,hashlib,subprocess
from openpyxl import load_workbook
from docx import Document
from docx.shared import Inches,Pt
from docx.oxml import OxmlElement
from docx.oxml.ns import qn

def main():
 ap=argparse.ArgumentParser();ap.add_argument('--workbook',required=True);ap.add_argument('--output-dir',required=True);a=ap.parse_args()
 base=Path(__file__).resolve().parent;out=Path(a.output_dir).resolve();out.mkdir(parents=True,exist_ok=True);src=Path(a.workbook).resolve();before=hashlib.sha256(src.read_bytes()).hexdigest()
 cfg=json.loads((base/'bindings.json').read_text());bindings=cfg['bindings'];w=load_workbook(src,data_only=True);scale=cfg['unit_scale'];alt=cfg['variant']=='alternative'
 def num(k):
  b=bindings[k];v=w[b['sheet']][b['cell']].value
  return float(v)*(scale if b['unit']!='fraction' else 1) if isinstance(v,(int,float)) and not isinstance(v,bool) and math.isfinite(v) else None
 def show(k):
  n=num(k)
  if n is None:return '不可计算'
  return f'{n*100:.2f}%' if bindings[k]['unit']=='fraction' else f'{n:,.3f}'.rstrip('0').rstrip('.')
 def ref(k):
  b=bindings[k];return "'"+b['sheet']+"'!"+b['cell']
 def cell(k):return show(k)+'\n'+ref(k)
 inp=cfg['input_cells']['cap_now'];v=w[inp['sheet']][inp['cell']].value;cap=v*scale if isinstance(v,(int,float)) else None
 scenario=cap is not None and abs(cap-cfg['original_capital'])>1e-6
 d=Document();sec=d.sections[0];sec.page_width=Inches(8.27);sec.page_height=Inches(11.69);sec.top_margin=Inches(.55);sec.bottom_margin=Inches(.55);sec.left_margin=Inches(.6);sec.right_margin=Inches(.6)
 normal=d.styles['Normal'];normal.font.name='Noto Sans CJK SC';normal.font.size=Pt(10);normal._element.get_or_add_rPr().rFonts.set(qn('w:eastAsia'),'Noto Sans CJK SC');normal.paragraph_format.space_after=Pt(6)
 sec.header.paragraphs[0].text='P15 | BEIS / BIS | 预算委员会研究简报（构造委托）'
 sec.footer.paragraphs[0].text='BIS / BEIS 财务资料 · OGL v3.0 · 作者研究与翻译，非政府背书'
 def p(t):d.add_paragraph(t)
 def title(t):d.add_heading(t,level=1)
 def page():d.add_page_break()
 def table(head,rows):
  t=d.add_table(rows=1,cols=len(head));t.style='Light Shading Accent 1'
  for c,v in zip(t.rows[0].cells,head):c.text=v
  t.rows[0]._tr.get_or_add_trPr().append(OxmlElement('w:tblHeader'))
  for row in rows:
   cells=t.add_row().cells
   for c,v in zip(cells,row):c.text=str(v)
   t.rows[-1]._tr.get_or_add_trPr().append(OxmlElement('w:cantSplit'))
  return t
 title('资本分类扩大，新增投入仍需补证' if not alt else '委员会可保留哪一种增长表述')
 p('研究对象为2015–16至2016–17的BEIS预算与会计边界。金额统一显示为百万英镑；所引单元格均在传入的当前 bridge.xlsx 中，底稿可以采用不同单位。原页码均指原报告，不是选页页序。')
 if cap is None:
  conclusion='当前资本输入缺失：撤回当前金额、同比方向和分类后余额的数值判断。缺值不是零，原披露10835仅保留为历史记录；请补证后重算。'
 elif num('capital_growth') is None or num('remaining') is None:
  conclusion='当前资本比较或研发解释缺少必要输入，相关率或余额不可计算，不能沿用历史结论。请补齐已披露依据或明确保留未知。'
 else:
  direction='增加' if num('capital_growth')>0 else ('减少' if num('capital_growth')<0 else '持平')
  conclusion=f'当前Capital DEL为{show("capital_current")}（{ref("capital_current")}），相对桥接基数{show("capital_base")}（{ref("capital_base")}）{direction}，变动率{show("capital_growth")}（{ref("capital_growth")}）。扣除约数研发分类解释后的余额约为{show("remaining")}（{ref("remaining")}）；这一余额不能认证为新增服务投入。'
 p(conclusion)
 if scenario:p('这是同事编辑情景，已偏离Financial Review原披露10835。下文按当前输入重算；SoPS精确表和附录仍是历史官方值，不是此情景的新控制数。不得把该情景当作政府更正或已发生支出。')
 elif cap is not None:p('委员会可保留“Capital DEL预算分类支出约增长122%”的有限事实表述，并同时说明主要受到研发资源转资本影响。不能据此批准“新增投入翻倍”的主张。')
 p('若要判断真实新增投入，应取得互斥、同边界、同分类的项目级变化桥及服务产出/价格资料。当前资料支持口径审查，不能识别重组本身的因果效果。')
 table(['构造旧稿','处理与业务理由'],[
 ('A：122%全是新增投入','限定为预算类别变化；研发重分类和部门边界不等于新增服务。'),
 ('B：扣除后精确新增，再加所有增加项','撤回精确识别。约数解释后的余额未分配；GIB、BBB、NDA和innovation未证互斥，不作盲加。'),
 ('C：差额放入教育或全部舍入','撤回强派。MoG合计还含政策对齐，列示职能不是完整归因矩阵。'),
 ('D：换附录基数得唯一真实率，slip即旧PDF','附录只能作带范围限定的描述。slip是更正通知，不能当未取得的历史PDF。')])
 page();title('先桥接边界，再比较两个年度' if not alt else '从控制数回溯前身和调整项')
 table(['资本预算与会计净费用（GBPm）','当前结果 / 真实坐标'],[(bindings[k]['label'],cell(k)) for k in ['capital_base','cap_control','capital_bridge_gap','net_base','net_control','net_bridge_gap','named_sum','net_mog','mog_unallocated']])
 p('资本桥：BIS旧边界2471 + BEIS重呈DECC 2309 + MoG/政策102 = 重列4882。会计净费用桥：8890 + 105262 − 2046 − 6 + 7 = 112107。来源：BIS PDF67/111/125与BEIS Note27 PDF208–211。集团使用PDF210，不能混入PDF211的core+agencies。完整当前输入及公式见上述实际绑定位置。')
 p('四项列示职能为教育−2016、ITEC−15、Offender Learning−1、Shareholder Executive−11（Note27 PDF208–209），合计及与MoG/政策合计差额见表。差额不是第五项已识别转出，也不能无证据断言全部为舍入。部门边界−6与前期调整+7另列，不并入职能转出。')
 p('Note1.5 PDF130：BEIS虽于2016-07-14成立，transfer by merger使该账期反映2016-04-01至2017-03-31全年并重列前期。DECC原报未取得，2309与105262仅为BEIS标明re-presented的列；不能声称独立核到了DECC原始vintage。')
 page();title('主表、附录与研发解释的范围')
 table(['比较（金额GBPm；率为%）','当前值 / 真实坐标'],[(bindings[k]['label'],cell(k)) for k in ['capital_change','capital_growth','rd_approx','remaining','sops_cap_old','sops_cap_now','sops_growth','annex_cap_old','annex_cap_now','annex_growth']])
 p('Financial Review PDF35–36以百万英镑披露；约5400不是精确分类转移额，原披露推得的553也只是这一约数之后的历史余额，当前情景余额以上表为准。其他叙述增加额为GIB约600、BBB87、NDA143、innovation700；未核对互斥与穷尽，不能叠加这些数来消灭余额。负的情景余额同样不能命名为已识别的削减。')
 p('附录Table1 PDF251–253与PDF254注释：跨年R&D已由资源改列资本，但2015–16没有按重列SoCNE全面更新，且该R&D重分类未进入2015–16重列SoCNE/SoPS。附录自身约6.23%的描述变化可作对照；它不能直接取代主表约122%并宣称得到唯一完全可比的新增投入率。')
 page();title('为什么会计费用与资本预算可以不同向')
 table(['预算资源到会计净费用（GBPm）','当前结果 / 真实坐标'],[(bindings[k]['label'],cell(k)) for k in ['sops2_old','sops2_control_old','sops2_gap_old','sops2_now','sops2_control_now','sops2_gap_now','rd_accounting_net','net_current','net_change','net_growth']])
 p('完整SoPS2桥在BEIS PDF107，原单位千英镑。当前底稿逐行保存全部带符号项，包括资本预算中的NDA修复费用、资本拨款、R&D成本与收入、养老金、非预算项目及集团内交易。2016–17 R&D成本6190.998与收入−342.822净加回5848.176，不能与财务回顾约5400的资本变动解释互换，更不能再加到资本增长里。')
 p('SoCNE PDF120的集团全年净费用为14842，比较年112107；与SoPS2的千英镑精确数有显示精度差，保留各自原数。净经营费用、持续经营净费用和全面净费用是其他行，不能混用。财务回顾PDF35解释2015–16核退役负债折现率变动影响很大；预算/会计费用下降不能直接推断服务减少或效率提高。')
 page();title('版本、取数需求及接手操作')
 p('现有BIS HC362原报和BEIS HC202当前已更正版。BEIS第一张真实更正单补印刷p158低/高碳价敏感性6480与6340，当前PDF159已含两行；第二张改印刷p81汇总多样性数据。BIS更正单改印刷p88 HMT目标28%为36%。这些均不改变本次资本控制数；没有取得更正前BEIS PDF，不能制造旧版本。')
 p('请财务同事提供：①同边界同分类的2015–16 Capital DEL重列及与附录差异的逐项桥；②研发、创新及金融交易等变动的互斥项目清单；③MoG/政策合计与四项职能转出的差额明细；④DECC原报告及重呈列转换记录；⑤如要谈新增服务投入，补价格、产出与现金/资本定义。取得前保留有界结论，不填造唯一答案。')
 p(f'当前资本输入位置：\'{inp["sheet"]}\'!{inp["cell"]}。研究结果工作表来自实际绑定：'+', '.join(dict.fromkeys(b['sheet'] for b in bindings.values()))+'。同事可以更名或换布局，但应同步bindings.json。')
 p('在当前研究簿修改输入后，LibreOffice重算、保存、关闭并重开；再运行handoff中的refresh.py命令生成本简报。保留原披露列、来源、历史会计桥和Method说明。刷新不会导入CSV覆盖编辑；遇空白只撤回受影响结论。情景测试不是官方新事件，不计D。')
 p('Contains public sector information licensed under the Open Government Licence v3.0. 来源：BIS Annual Report and Accounts 2015–16，BEIS Annual Report and Accounts 2016–17及真实更正单。本文系作者选择、计算、翻译与改编；非官方背书。许可正文与逐资产范围随输入提供。')
 raw=out/'report_raw';raw.mkdir(exist_ok=True);d.save(raw/'research.docx')
 cmd=['/usr/bin/python3',str(base/'native_office.py'),'--input',str(raw/'research.docx'),'--output',str(out/'research.docx'),'--evidence',str(out/'report_native/evidence.json')]
 r=subprocess.run(cmd,capture_output=True,text=True,timeout=180);(out/'report_native_command.log').write_text(r.stdout+'\n'+r.stderr)
 if r.returncode:raise RuntimeError('Native report failed; see local command log')
 after=hashlib.sha256(src.read_bytes()).hexdigest();assert before==after,'Refresh modified the supplied workbook'
 (out/'refresh_receipt.json').write_text(json.dumps({'workbook_sha256_before':before,'workbook_sha256_after':after,'workbook_unchanged':True,'variant':cfg['variant'],'bindings_sha256':hashlib.sha256((base/'bindings.json').read_bytes()).hexdigest(),'metrics':{k:num(k) for k in bindings},'scenario':scenario,'missing_capital':cap is None,'report_sha256':hashlib.sha256((out/'research.docx').read_bytes()).hexdigest(),'pdf_sha256':hashlib.sha256((out/'research.pdf').read_bytes()).hexdigest(),'strict_pass':None},ensure_ascii=False,indent=2))
 print('refreshed from current workbook; workbook unchanged')
if __name__=='__main__':main()
