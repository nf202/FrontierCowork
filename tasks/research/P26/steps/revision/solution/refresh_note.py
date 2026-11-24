"""Reference update method: consume native Calc caches and preserve real prior claims."""
from pathlib import Path
import argparse,json
from openpyxl import load_workbook
p=argparse.ArgumentParser();p.add_argument('--stage',required=True);p.add_argument('--output-dir',default='/work/out');p.add_argument('--prior-dir',default='/work/collected/draft');a=p.parse_args();O=Path(a.output_dir);w=load_workbook(O/'employment.xlsx',data_only=True);s=w['Analysis']
rows=[]
for row in list(s.values)[1:]:
 if not row[1]:continue
 rows.append(row)
f=lambda x:f'{float(x):,.1f}'
text='# Q4 2024 用工研究｜'+('范围和用途修订' if a.stage=='revision' else '季调趋势初稿')+'\n\n'
text+='依据 BLS 2025-01-10 Employment Situation 的 B-1；全国非农工资单岗位，以下水平和变化均为千岗位。2024 年 11、12 月为初步数；历史发布快照不能混入以后修订。不是独立劳动者人数、空缺数或招聘人数。来源研究副本 bls_B1_20250110.html 的同行行标题与列头，及 bls_release_notes.txt 的 Establishment survey / Seasonal adjustment / Revisions 说明。\n\n'
text+='工作簿 Source!B2:I6 保留原始配对值，J 列保留官方行定位；Analysis 的各行由 Source 引用计算，G/H/I/J/K 列依次为逐月、累计、同比差和同比百分比；Dashboard 为原生图。industry_mapping.csv 是范围索引。\n\n'
text+='|范围/行业|状态|Dec23|Oct24|Nov24|Dec24|Nov-Oct|Dec-Nov|Dec-Oct|Dec同比|同比%|窗口最高月份|簿定位|\n|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---|---|\n'
for i,row in enumerate(rows,2):
 peaks='/'.join(m for m,v in zip(['10月','11月','12月'],row[3:6]) if abs(v-max(row[3:6]))<.0001)
 text+='|'+str(row[0])+'|'+str(row[1])+'|'+'|'.join(f(x) for x in row[2:10])+'|'+f'{float(row[10]):.2f}'+'|'+peaks+f'|Analysis!C{i}:L{i}|\n'
if a.stage=='draft':
 text+='\n两行业合计季调走势：11月较10月下降 '+f(-rows[0][6])+' 千，12月较11月增加 '+f(rows[0][7])+' 千；零售贡献 '+f(rows[1][7])+' 千，运输仓储贡献 '+f(rows[2][7])+' 千。季调去除了规律季节影响，适合看趋势，不是实际旺季人数。\n\n'
 text+='- R1：先复核零售11月季调回落、12月反弹背后的客户需求信号，不能把反弹直接当实际旺季证据。\n'
 text+='- R2：对零售和运输仓储两类客户扩大访谈，确认12月季调增加是否对应各自订单；扩大访谈不是批准加人。\n'
 text+='- R3：任何招聘或排班预案均等待客户订单、地理覆盖、工时、生产率、离职及空缺资料；全国净岗位变化不能替代本地招聘人数。\n'
else:
 oldsa,oldnsa,newsa,newnsa=rows[:4]
 text+='\n当前主分析为 Retail trade、Couriers and messengers、Warehousing and storage 的 NSA 非重叠组合。父行业 Transportation and warehousing 已排除，Utilities 未纳入。该组合是本地业务代理，不是 BLS 发布的一条官方总系列。\n\n'
 text+='同范围先换调整状态：原组合12月水平从 '+f(oldsa[5])+'（SA）变为 '+f(oldnsa[5])+'（NSA），差 '+f(oldnsa[5]-oldsa[5])+' 千；11→12月变化从 '+f(oldsa[7])+' 变为 '+f(oldnsa[7])+ ' 千。再固定 NSA 改范围：12月水平由 '+f(oldnsa[5])+' 变为 '+f(newnsa[5])+' 千，减少 '+f(oldnsa[5]-newnsa[5])+' 千；月变化由 '+f(oldnsa[7])+' 变为 '+f(newnsa[7])+' 千。前者是调整状态差异，后者是覆盖范围差异，都不是新增修订版本或实际就业损失。反向顺序也会得到同一终点。\n\n'
 text+='当前组合10→12月增加 '+f(newnsa[8])+' 千（'+f(newnsa[8]/newnsa[3]*100)+'%），12月同比 '+f(newnsa[9])+' 千（'+f'{float(newnsa[10]):.2f}'+'%）。这是所给三个月的观察，不能定为全年最高或证明可重复的季节规律。SA 背景与 NSA 主图保持各自标签。指数图 October=100 仅比较相对水平轨迹，不代表招聘强度或需求弹性。\n\n'
 for j in [5,7,9]:
  r=rows[j];prior=rows[j-1];peaks='/'.join(m for m,v in zip(['10月','11月','12月'],r[3:6]) if abs(v-max(r[3:6]))<.0001)
  text+=r[0]+'：NSA 11→12月 '+f(r[7])+' 千，SA 同期 '+f(prior[7])+' 千；NSA 观测窗口最高为 '+peaks+'。'
  if r[7]>0:text+='可以优先核实增加对应的工作负荷，但不直接授权增加员工。'
  elif r[7]<0:text+='末月回落须独立核实，不能沿用组合增长来主张该行业继续扩班；也不能据此直接裁减。'
  else:text+='当月持平，不能从总量增长推断扩班。'
  text+='\n\n'
 priorpath=Path(a.prior_dir)/'research_note.md';prior=priorpath.read_text();claims=[x for x in prior.splitlines() if x.startswith('- R')]
 if not claims:claims=[x for x in prior.splitlines() if x.strip()][:5]
 text+='真实初稿逐项处置（原文来自受信归档，未改写历史）：\n\n'
 for claim in claims:
  if '客户应直接' in claim or '全年峰值' in claim:decision='撤回：该断言不能由所给季调/短窗口全国数据支持，应按当前 NSA 范围重审，并等待客户业务资料。'
  elif claim.startswith('- R2'):decision='修改：原范围已不适用；访谈对象改为零售、快递与仓储，按 NSA 分行业变化分别核实，不将运输父行业继续计入。'
  else:decision='保留其有条件的研究用途，原 SA 范围仅作历史背景；主排班讨论改读当前 NSA 证据，不把趋势信号等同于实际用工需求。'
  text+='> '+claim+'\n\n'+decision+'\n\n'
 text+='更新建议：先访谈快递客户核实年末增加及订单时点；零售单独核对门店客流与班次；仓储按上表本窗口峰值及末月方向独立核实订单、生产率或外包变化。没有本地量和工时，不能确定人数。保留跨年订单和全年月度资料需求，后续窗口增加或估计修订须重做峰值判断。\n'
text+='\n更新方法：在本簿 Source 中编辑有依据的数值，Calc 执行全部重算并保存；刷新独立研究说明时从保存后的 Analysis 缓存重读，复核峰值、方向和建议。历史归档不修改。附带 refresh_note.py 是本参考的可重复更新方法，正式交付也允许有文档说明的人工同步。\n'
(O/'research_note.md').write_text(text)
