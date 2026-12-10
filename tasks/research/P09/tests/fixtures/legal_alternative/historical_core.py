#!/usr/bin/env python3
"""P09 descriptive waste composition analysis. Python standard library only; offline."""
import re
import argparse, csv, hashlib, html, json, math, pathlib, zipfile
import xml.etree.ElementTree as ET
N={'t':'urn:oasis:names:tc:opendocument:xmlns:table:1.0','o':'urn:oasis:names:tc:opendocument:xmlns:office:1.0'}
YEARS=(2010,2020); GEOS=('England','UK','Rest_of_UK')
def attr(e,ns,k,default=None):return e.get('{'+N[ns]+'}'+k,default)
def txt(e):return ' '.join(''.join(e.itertext()).split())
def summ(v):
 v=list(v);return math.fsum(v) if all(x is not None for x in v) else None
def calc(f,*v):return f(*v) if all(x is not None for x in v) else None
def div(a,b):return a/b if a is not None and b is not None and b>0 else None
def diff(a,b):return calc(lambda a,b:a-b,a,b)
def direction(v):return 'unidentified' if v is None else 'increase' if v>0.01 else 'decrease' if v< -0.01 else 'flat'
def fmt(v,dec=3):return '未识别' if v is None else f'{v:,.{dec}f}'
def colname(i):
 s=''
 while i:i,r=divmod(i-1,26);s=chr(65+r)+s
 return s

def main():
 p=argparse.ArgumentParser();p.add_argument('--input-dir',default='/work/input');p.add_argument('--output-dir',default='/work/out');args=p.parse_args()
 inp=pathlib.Path(args.input_dir);out=pathlib.Path(args.output_dir);out.mkdir(parents=True,exist_ok=True)
 contract=json.loads((inp/'output_contract.json').read_text());generated=[]
 def writecsv(name,rows):
  fields=list(contract['files'][name]['columns'])
  for r in rows:
   for k in r:
    if k not in fields:fields.append(k)
  with (out/name).open('w',encoding='utf-8',newline='') as f:
   w=csv.DictWriter(f,fieldnames=fields);w.writeheader()
   for row in rows:
    w.writerow({k:('true' if v else 'false') if isinstance(v,bool) else format(v,'.17g') if isinstance(v,float) else v for k,v in row.items()})
  generated.append(name)
 evidence=[]
 def ev(key,typ,file,loc,excerpt,supports):evidence.append(dict(claim_key=key,claim_type=typ,source_file=file,locator=loc,excerpt=excerpt,supports=supports))
 root=ET.fromstring(zipfile.ZipFile(inp/'waste.ods').read('content.xml'))
 tables={attr(t,'t','name'):t for t in root.findall('.//t:table',N)}
 sheets={'England':'Waste_Gen_Eng_2010_to_2024','UK':'Waste_Gen_UK_2010_to_2020'}
 data={};reasons={};anchors={};desc={};coverage={};naces=[];ndesc=[]
 def expanded(t):
  rows=[];ri=1
  for row in t.findall('t:table-row',N):
   cells=[]
   for c in row:
    if c.tag not in ('{'+N['t']+'}table-cell','{'+N['t']+'}covered-table-cell'):continue
    count=int(attr(c,'t','number-columns-repeated','1'))
    cells.extend([c]*min(count,max(0,22-len(cells))))
   rep=int(attr(row,'t','number-rows-repeated','1'))
   rows.append((ri,cells));ri+=rep
  return rows
 for g,name in sheets.items():
  rows=expanded(tables[name]);coverage[g]=set()
  header_idx=next(j for j,(_,cc) in enumerate(rows) if len(cc)>=22 and txt(cc[4])=='A' and txt(cc[5])=='B')
  naces=[txt(c) for c in rows[header_idx][1][4:21]];ndesc=[txt(c) for c in rows[header_idx-1][1][4:21]]
  ev('coverage_'+g,'native_fact','waste.ods',name+'!A1:V13',txt(rows[0][1][0]),'generation表范围、吨单位、17行业；不是treatment、WfH或C&I汇总')
  for ri,cells in rows:
   if len(cells)<22:continue
   match=re.match(r'^(\d{4})(?:\([a-z]\))?$',txt(cells[0]))
   try:y=int(float(attr(cells[0],'o','value'))) if attr(cells[0],'o','value') is not None else int(match.group(1))
   except (ValueError,TypeError,AttributeError):continue
   if txt(cells[3])!='Total':continue
   coverage[g].add(y)
   if y not in YEARS:continue
   code=txt(cells[1]);desc[code]=txt(cells[2])
   for j,c in enumerate(cells[4:22]):
    key=(g,y,code,j);loc=f'{name}!{colname(j+5)}{ri}'
    val=attr(c,'o','value');reason=''
    try:v=float(val)
    except (ValueError,TypeError):v=None;reason='无有效原生office:value（空、z或无值）'
    if v is not None and (not math.isfinite(v) or v<0):v=None;reason='非有限或负质量'
    if txt(c).lower()=='z':v=None;reason='z为不适用，按缺失处理'
    data[key]=v;reasons[key]=reason;anchors[key]=loc
    ev(f'cell_{g}_{y}_{code}_{j}','native_fact','waste.ods',loc,f'office:value={val}; display={txt(c)}',f'{y} {g} {code}; '+(naces[j] if j<17 else '源总量列')+'; '+(reason or '原生吨数，包括零'))
 codes=[c for c in desc if c!='Total'];assert len(codes)==33 and len(naces)==17
 rawrest={}
 for y in YEARS:
  for c in codes+['Total']:
   for i in range(18):
    key=('Rest_of_UK',y,c,i);a=data.get(('UK',y,c,i));b=data.get(('England',y,c,i));v=diff(a,b);rawrest[y,c,i]=v
    reason=''
    if v is None:reason='UK或England原生单元格缺失'
    elif v < -1e-7:reason='包含关系失败：UK−England < −1e-7吨';v=None
    elif v<0:v=0.0
    data[key]=v;reasons[key]=reason;anchors[key]='; '.join(anchors[g,y,c,i] for g in ('UK','England'))
 def x(g,y,c,i):return data.get((g,y,c,i))
 totals={(g,y,i):summ(x(g,y,c,i) for c in codes) for g in GEOS for y in YEARS for i in range(17)}
 grand={(g,y):summ(totals[g,y,i] for i in range(17)) for g in GEOS for y in YEARS}
 weights={(g,y,i):div(totals[g,y,i],grand[g,y]) for g in GEOS for y in YEARS for i in range(17)}
 common=[weights['UK',2010,i] for i in range(17)]
 def cell_reason(g,y,c,i):return reasons.get((g,y,c,i),'缺失行')
 def dependency_reasons(g):
  return sorted(set(f'{y}/{c}/{naces[i]}: {cell_reason(g,y,c,i)}' for y in YEARS for c in codes for i in range(17) if x(g,y,c,i) is None))
 def status(vals,g=None):
  if all(v is not None for v in vals):return 'identified'
  return 'containment_failed' if g=='Rest_of_UK' and any('包含关系失败' in s for s in dependency_reasons(g)) else 'missing_dependency'
 industries={};results=[]
 for c in codes:
  for g in GEOS:
   ir=[]
   for i,n in enumerate(naces):
    a,b=[x(g,y,c,i) for y in YEARS];t0,t1=[totals[g,y,i] for y in YEARS];r0,r1=div(a,t0),div(b,t1);w0,w1=[weights[g,y,i] for y in YEARS]
    dr=diff(r1,r0)
    W=calc(lambda a,b,d:100*(a+b)/2*d,w1,w0,dr)
    C=calc(lambda a,b,c,d:100*(a+b)/2*(c-d),r1,r0,w1,w0)
    st=calc(lambda w,d:100*w*d,common[i],dr)
    row=dict(ewc_code=c,geography=g,nace_code=n,nace_description=ndesc[i],mass_2010_t=a,mass_2020_t=b,total_waste_2010_t=t0,total_waste_2020_t=t1,category_rate_2010_pct=calc(lambda v:100*v,r0),category_rate_2020_pct=calc(lambda v:100*v,r1),geography_weight_2010_pct=calc(lambda v:100*v,w0),geography_weight_2020_pct=calc(lambda v:100*v,w1),common_weight_pct=calc(lambda v:100*v,common[i]),within_contribution_pp=W,composition_contribution_pp=C,standardized_contribution_pp=st)
    row['status']=status([a,b,t0,t1,r0,r1,w0,w1,common[i],W,C,st],g)
    if row['status']!='identified':row['reason']='字段按数值依赖留空；行业总量须33叶类别完整且份额分母>0；地区权重须17行业完整；标准权重须UK2010完整。详见report与原生单元格证据。'
    ir.append(row)
   industries[c,g]=ir
   mass=[summ(x(g,y,c,i) for i in range(17)) for y in YEARS]
   share=[calc(lambda v:100*v,div(mass[j],grand[g,y])) for j,y in enumerate(YEARS)]
   std=[calc(lambda v:100*v,summ(calc(lambda w,r:w*r,common[i],div(x(g,y,c,i),totals[g,y,i])) for i in range(17))) for y in YEARS]
   delta=diff(share[1],share[0]);ds=diff(std[1],std[0]);W=summ(r['within_contribution_pp'] for r in ir);C=summ(r['composition_contribution_pp'] for r in ir)
   ad,sd=direction(delta),direction(ds)
   row=dict(ewc_code=c,ewc_description=desc[c],geography=g,start_year=2010,end_year=2020,start_mass_t=mass[0],end_mass_t=mass[1],absolute_change_t=diff(mass[1],mass[0]),start_aggregate_share_pct=share[0],end_aggregate_share_pct=share[1],aggregate_change_pp=delta,start_standardized_share_pct=std[0],end_standardized_share_pct=std[1],standardized_change_pp=ds,within_effect_pp=W,composition_effect_pp=C,kitagawa_residual_pp=calc(lambda d,w,c:d-w-c,delta,W,C),aggregate_direction=ad,standardized_direction=sd,direction_reversal={ad,sd}=={'increase','decrease'},selected_contrast=False)
   row['status']=status(mass+share+std+[delta,ds,W,C],g)
   if row['status']!='identified':row['reason']='依赖项缺失、包含关系失败或非正分母；保留独立可计算字段。'
   results.append(row)
 eng=[r for r in results if r['geography']=='England']
 candidates=[r for r in eng if r['direction_reversal']]
 complete=all(r['status']=='identified' for r in eng)
 selected=sorted(candidates,key=lambda r:(-abs(r['aggregate_change_pp']-r['standardized_change_pp']),r['ewc_code']))[0]['ewc_code'] if complete and candidates else None
 selection_status='identified' if complete else 'unidentified'
 for r in results:r['selected_contrast']=r['ewc_code']==selected
 requested=['10.1']+([selected] if selected and selected!='10.1' else [])
 detailed=[r for c in requested for g in GEOS for r in industries[c,g]]
 recon=[];sourceaudit=[]
 for y in YEARS:
  for g in GEOS:
   for i,n in enumerate(naces):
    leaf=totals[g,y,i];reported=x(g,y,'Total',i);res=diff(leaf,reported)
    vals=[rawrest[y,c,i] for c in codes+['Total']]
    minimum=min((v for v in vals if v is not None),default=None)
    contained=not any(v is not None and v < -1e-7 for v in vals)
    if any(v is None for v in vals) and contained:contained=None
    st='containment_failed' if contained is False else 'missing_dependency' if res is None else 'additivity_failed' if abs(res)>0.01 else 'identified'
    recon.append(dict(year=y,nace_code=n,geography=g,leaf_category_sum_t=leaf,reported_total_row_t=reported,additivity_residual_t=res,minimum_rest_of_uk_cell_t=minimum,containment_valid=contained,status=st))
   for c in codes+['Total']:
    a=summ(x(g,y,c,i) for i in range(17));b=x(g,y,c,17);res=diff(a,b)
    st='missing_dependency' if res is None else 'source_column_additivity_failed' if abs(res)>0.01 else 'identified'
    if g=='Rest_of_UK' and any('包含关系失败' in cell_reason(g,y,c,i) for i in range(18)):st='containment_failed'
    sourceaudit.append(dict(year=y,geography=g,ewc_code=c,industry_sum_t=a,reported_total_column_t=b,residual_t=res,status=st))
 scope=[]
 for y in range(2010,2025):
  sched=y%2==0;ea=y in coverage['England'];ua=y in coverage['UK']
  reason='固定共同端点' if y in YEARS else '奇数年未排期，不是缺报' if not sched else '共同双年观察，非固定端点' if ua and ea else 'UK覆盖截至2020；England单独有资料'
  scope.append(dict(year=y,scheduled=sched,england_available=ea,uk_available=ua,joint_status='included' if y in YEARS else 'available_not_endpoint' if ea and ua else 'excluded',reason=reason,provisional=y==2024 and ea))
 for ri,cells in expanded(tables['Notes']):
  if ri in (78,83,84,87,88,92,93,95,96,99,100,114):ev('note_'+str(ri),'native_fact','waste.ods',f'Notes!A{ri}',txt(cells[0]),'范围、材料/行业含义和方法限制')
 lines=(inp/'waste_report.txt').read_text().splitlines()
 for a,b,key in [(589,589,'no_reconciliation'),(755,757,'method_scope'),(773,781,'reuse'),(783,783,'revision')]:ev(key,'native_fact','waste_report.txt',f'lines {a}–{b}', '\n'.join(lines[a-1:b]),'官方方法与限制；Scotland生成例外：households、dredging、mining、sewage；Wales仅C&I沿用')
 for key,statement in [('common_weight','w*=UK2010全部垃圾17行业份额；仅垃圾生成构成标准，不是人口、就业或产出暴露调整'),('decomposition','T为33叶类别和；S=100Σx/ΣT；S*=100Σw*r；W=100Σ平均w×Δr；C=100Σ平均r×Δw；标准化行业贡献=100w*Δr。描述性恒等式，不作因果解释'),('screen','全部33个England类别完整才筛选；ΔS与ΔS*在±0.01百分点死区之外反向，最大|ΔS−ΔS*|，精确平局EWC字典序；死区非置信区间'),('rest','Rest_of_UK=UK−England逐单元格；<−1e-7吨缺失且标记包含失败；[−1e-7,0)取0'),('missing','z、空、无原生值、非有限、负质量视为缺失；分母非正未知；按依赖保留局部结果；源Total仅对账')]:ev(key,'constructed_assumption','analysis.py',key,statement,'委托给定的构造规则，非Defra官方推断')
 for name,rows in [('scope_audit.csv',scope),('category_results.csv',results),('industry_decomposition.csv',detailed),('reconciliation.csv',recon),('source_column_audit.csv',sourceaudit),('evidence.csv',evidence)]:writecsv(name,rows)
 make_report(out,results,industries,requested,selected,selection_status,eng,candidates,recon,sourceaudit,dependency_reasons,grand,naces,ndesc)
 generated.append('report.md')
 make_figure(out,results,requested,desc);generated.append('figure.svg')
 sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
 manifest=dict(command='python /work/out/analysis.py --input-dir /work/input --output-dir /work/out',source_sha256={str(p.relative_to(inp)):sha(p) for p in sorted(inp.rglob('*')) if p.is_file()},output_sha256={n:sha(out/n) for n in generated},parameters=dict(start_year=2010,end_year=2020,direction_deadband_pp=0.01,common_weight_geography='UK',common_weight_year=2010,containment_tolerance_t=1e-7,additivity_tolerance_t=0.01),selected_contrast=selected,selection_status=selection_status,counts=dict(candidate_years=15,leaf_categories=33,geographies=3,nace_industries=17,category_results_rows=len(results),industry_decomposition_rows=len(detailed),reconciliation_rows=len(recon),source_column_audit_rows=len(sourceaudit)),selection_reason='England筛选依赖缺失，整个筛选未识别' if not complete else '最大反向差距' if selected else '无类别符合固定反向规则',status_aliases={})
 (out/'run_manifest.json').write_text(json.dumps(manifest,ensure_ascii=False,indent=2)+'\n')
 print(json.dumps({'selected':selected,'selection_status':selection_status,'rows':manifest['counts']},ensure_ascii=False))

def make_report(out,results,industries,requested,selected,selection_status,eng,candidates,recon,sourceaudit,dependency_reasons,grand,naces,ndesc):
 lookup={(r['ewc_code'],r['geography']):r for r in results}
 s=['# 2010—2020垃圾变化中的行业构成效应','', '复核结论：仅凭Household & similar wastes（10.1）的总量或总份额变化，不能认定所有行业普遍改变了垃圾产生结构。下文逐地区区分行业内部份额、垃圾行业构成及行业变化覆盖面；它们是描述性证据，不是政策或行为的因果效应。','', '这里“行业”按原表17列，包含EP_HH Households这一特殊活动组。10.1是材料行，可由任何行业产生；EP_HH是来源列，不能替代10.1（证据：Notes!A83、A88）。量的变化也不能等同于份额的变化。','', '## 范围与可复算规则','', '仅用Waste_Gen_Eng_2010_to_2024与Waste_Gen_UK_2010_to_2020的Total危险性合计。逐单元格读取ODS的office:value，不使用显示文字推算，保留原生零；不加入处理表、Waste from Households或C&I汇总。33个叶材料类别保留原生合并代码（08*排除08.1和08.41，后两项单列）；17行业分母由33个叶材料相加。源Total材料行和Total列仅作为独立对账见证。','', '2010—2024共15个候选年：奇数年未排期；共同双年观察为2010、2012、2014、2016、2018、2020，但本分析固定2010与2020，不对中间年份插值。2022、2024有England资料而无UK覆盖；2024 England为临时值，不进入端点。scope_audit.csv逐年区分这些情形。','', '令x为材料吨数，T为行业33叶类别吨数和，r=x/T，w=T/ΣT。总份额S=100Σx/ΣT，固定标准S*=100Σw*r。共同w*固定为UK2010全部垃圾的行业构成；它比较垃圾生成构成，不调整人口、就业、产出或活动暴露。','', '对称分解：W=100Σ[(w₁+w₀)/2]Δr；C=100Σ[(r₁+r₀)/2]Δw；ΔS=W+C。固定标准行业贡献为100w*Δr，合计ΔS*，不等于W。本文“构成主导”严格指该地区该材料|C|>|W|；“内部主导”指相反。相抵表示W与C反号，相互增强表示同号；主导不代表变化的因果来源。','', '所有方向标签采用±0.01百分点实用死区。该死区仅是展示敏感性规则，不是统计置信区间；行业正负数按未舍入变化的严格符号统计，不使用该死区。','', '## 全类别筛选','']
 if selection_status!='identified':s+=['England至少一个类别的筛选依赖缺失，33类别联合筛选未识别；不从剩余类别另选对照。']
 elif not selected:s+=['完成33类别全表后，没有类别符合预设反向规则；未放宽死区或筛选范围。']
 else:
  r=lookup[selected,'England'];s += [f'在33类别全表完成后，England有{len(candidates)}个类别的ΔS与ΔS*均在死区之外且反向。按最大|ΔS−ΔS*|选出 **{selected} {r["ewc_description"]}**：差距{fmt(abs(r["aggregate_change_pp"]-r["standardized_change_pp"]))}百分点。精确平局按EWC代码字典序。所有类别、地区结果见category_results.csv。','', '| England反向候选 | ΔS（百分点） | ΔS*（百分点） | 绝对差距 |','|---|---:|---:|---:|']
  for q in sorted(candidates,key=lambda r:(-abs(r['aggregate_change_pp']-r['standardized_change_pp']),r['ewc_code'])):s += [f'| {q["ewc_code"]} {q["ewc_description"]} | {fmt(q["aggregate_change_pp"])} | {fmt(q["standardized_change_pp"])} | {fmt(abs(q["aggregate_change_pp"]-q["standardized_change_pp"]))} |']
 for c in requested:
  s += ['',f'## {c} {lookup[c,"England"]["ewc_description"]}','','单位：质量为吨、份额为%、变化及分解为百分点。未识别字段明确标记；保留可计算单端点。','', '| 地区 | 2010量 | 2020量 | 量变化 | S₀ | S₁ | ΔS | S*₀ | S*₁ | ΔS* | W | C |','|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|']
  for g in GEOS:
   q=lookup[c,g];fields=['start_mass_t','end_mass_t','absolute_change_t','start_aggregate_share_pct','end_aggregate_share_pct','aggregate_change_pp','start_standardized_share_pct','end_standardized_share_pct','standardized_change_pp','within_effect_pp','composition_effect_pp']
   s += ['| '+g+' | '+' | '.join(fmt(q[k],0 if i<3 else 3) for i,k in enumerate(fields))+' |']
  for g in GEOS:
   q=lookup[c,g];ir=industries[c,g];s+=['',f'### {g}','']
   w,co=q['within_effect_pp'],q['composition_effect_pp'];ad=q['aggregate_direction'];sd=q['standardized_direction']
   names={'increase':'上升','decrease':'下降','flat':'落在实用死区内','unidentified':'未识别'}
   s += [f'总份额变化{names[ad]}；固定标准份额变化{names[sd]}。'+('存在死区外方向反转，显示总份额对行业垃圾构成敏感。' if q['direction_reversal'] else '方向是否一致不构成所有行业同向变化的证据。')]
   if w is not None and co is not None:
    dominant='构成主导（|C|>|W|）' if abs(co)>abs(w) else '内部主导（|W|>|C|）' if abs(w)>abs(co) else '两项绝对值相等'
    relation='相互抵消' if w*co<0 else '相互增强' if w*co>0 else '至少一项为零'
    s += [f'W={fmt(w)}，C={fmt(co)}，两项{relation}，本地区本类别为{dominant}。恒等式残差{q["kitagawa_residual_pp"]:.3g}百分点。']
   else:s+=['W或C依赖缺失；本地区本类别的主导性及分解结论未识别。']
   dr=[diff(r['category_rate_2020_pct'],r['category_rate_2010_pct']) for r in ir]
   pos=sum(v is not None and v>0 for v in dr);neg=sum(v is not None and v<0 for v in dr);zero=sum(v==0 for v in dr);miss=sum(v is None for v in dr)
   breadth='行业份额有升有降，不能表述为所有行业同向改变。' if pos and neg else '存在份额不变的行业，不能表述为所有行业都改变。' if zero else '仍有缺失行业，不能判断所有行业的变化。' if miss else '可识别行业的份额均同向变化，但这仍是描述性观察。'
   s += [f'行业内部份额r变化：正{pos}、负{neg}、零{zero}、缺失{miss}（共17）。已识别的非零变化共{pos+neg}个行业。'+('因此本类别的17个行业内部份额在数值上确实全部发生端点变化；这是逐行业明细支持的有限描述，而非总量方向证明的普遍行为改变。' if pos+neg==17 else '不能将混合方向等同于没有变化，也不能把非零端点差异直接解释为行为改变。')+f'{breadth}'+(f'严格上升的行业占已识别行业多数（{pos}/{17-miss}）。' if pos>(17-miss)/2 else f'严格下降的行业占已识别行业多数（{neg}/{17-miss}）。' if neg>(17-miss)/2 else '没有严格同向的已识别行业多数。'),'', '| 贡献口径 | 正/负/零/缺失行业数 | 正贡献和 | 负贡献和 | 合计 | 主要正贡献行业 | 主要负贡献行业 |','|---|---|---:|---:|---:|---|---|']
   for key,label in [('standardized_contribution_pp','固定标准'),('within_contribution_pp','W 内部'),('composition_contribution_pp','C 构成')]:
    vs=[r[key] for r in ir];pp=[r for r in ir if r[key] is not None and r[key]>0];nn=[r for r in ir if r[key] is not None and r[key]<0]
    def drivers(rows,reverse):
     rr=sorted(rows,key=lambda r:r[key],reverse=reverse)[:2]
     return '；'.join(f'{r["nace_code"]} ({fmt(r[key])})' for r in rr) or '无'
    counts=f'{len(pp)}/{len(nn)}/{sum(v==0 for v in vs)}/{sum(v is None for v in vs)}'
    s += [f'| {label} | {counts} | {fmt(math.fsum(r[key] for r in pp))} | {fmt(math.fsum(r[key] for r in nn))} | {fmt(summ(vs))} | {drivers(pp,True)} | {drivers(nn,False)} |']
   s+=['', '正负贡献和是已识别行业的部分和；仅当缺失数为零时，合计代表完整地区效应。主要驱动列按贡献大小列前两位，不能将贡献集中度等同于行业多数。C描述垃圾总量在行业之间重新分布、以及各行业材料份额水平的共同结果；它不直接测量就业或产出结构。']
   for effect,explain in [('within_contribution_pp','内部项'),('composition_contribution_pp','构成项')]:
    known=[r for r in ir if r[effect] is not None]
    if known:
     lead=max(known,key=lambda r:abs(r[effect]))
     if lead[effect]!=0:
      measure='category_rate' if effect=='within_contribution_pp' else 'geography_weight'
      a,b=lead[measure+'_2010_pct'],lead[measure+'_2020_pct']
      concept='行业内部该材料占比' if effect=='within_contribution_pp' else '该行业在本地区全部垃圾中的权重'
      s += [f'{explain}绝对贡献最大的行业为{lead["nace_code"]}（{lead["nace_description"]}），贡献{fmt(lead[effect])}百分点；{concept}由{fmt(a)}%变为{fmt(b)}%。这说明本项的主要记账路径，不构成行为原因解释。']
   if q['standardized_change_pp'] is not None and abs(q['standardized_change_pp'])<0.0005:
    s += [f'固定标准变化的未归零近零值为{q["standardized_change_pp"]:+.6f}百分点；三位小数显示的负零不表示精确零。']
 s += ['', '## 对账、局部未知与包含关系','', 'Rest_of_UK是UK−England逐单元格相减的构造地区，不是另一个独立发布的国别估计。小于−1e-7吨的差值保留在对账最小值中并标记包含失败，依赖质量设为空；不截成零。[−1e-7,0)仅当作浮点噪声取0。','', 'z、空、缺少office:value、非有限值和负质量均作缺失。行业一个叶类别缺失，会影响该行业T、地区权重与所有地区总份额；其他行业的r与固定标准贡献在其自身依赖完整时仍保留。UK2010任一分母缺失会使共同标准权重及其依赖结果未识别；不使用源Total补齐。非正分母亦不可识别。CSV空字段与status/reason共同表达未知；证据表记录原生输入定位。','', '| 地区 | 全部垃圾2010（吨） | 全部垃圾2020（吨） |','|---|---:|---:|']
 for g in GEOS:s += [f'| {g} | {fmt(grand[g,2010],0)} | {fmt(grand[g,2020],0)} |']
 for label,rows,col in [('材料行与33叶类别和',recon,'additivity_residual_t'),('源总量列与17行业和',sourceaudit,'residual_t')]:
  errors=[r for r in rows if r[col] is not None and abs(r[col])>0.01];unknown=[r for r in rows if r[col] is None];maxerr=max((abs(r[col]) for r in rows if r[col] is not None),default=None)
  s += ['',f'{label}对账：超过0.01吨的记录{len(errors)}条；残差未知{len(unknown)}条；可计算最大绝对误差{fmt(maxerr,9)}吨。误差不用于修改估计。']
  for r in errors:s += [f'- {r["geography"]} {r["year"]} {r.get("nace_code",r.get("ewc_code"))}：{fmt(r[col],6)}吨。']
 for g in GEOS:
  rr=dependency_reasons(g)
  if rr:s+=['',f'{g}原生/相减质量缺失原因（每项均指Total危险性合计叶材料）：']+[f'- {r}' for r in rr]
 s += ['', '## 证据与解释限制','', '事实依据见evidence.csv的native_fact；本委托给定的共同标准、死区、分解、Rest构造和缺失规则另列constructed_assumption。每个端点、材料、行业及源总量列均有精确sheet!cell锚点，另保留原生value与显示文字，便于复核。','', '2026发布说明明确：2020 England和UK生成及处理总量因采矿垃圾计算错误而修订（Revisions!A7、A63:F63；Notes!A99；waste_report.txt第783行）。使用本次发布的修订后值；资料不提供逐单元格修订沿革，因此不声称每个材料或行业改了多少，也不虚构口径断点。2024 England生成临时值源于非危险C&D估计临时性（Notes!A100），不用于本分析。','', 'Scotland受网络攻击影响，2020多数总垃圾生成和处理数据沿用2018；生成端明确例外使用2020数据：waste from households、dredging、mining、sewage。处理端的例外为焚烧、填埋、疏浚和采矿垃圾处理，本分析不使用处理端。Wales因疫情下未重新推算C&I调查总量，2020 C&I生成沿用2018；不能将此概括为Wales所有垃圾均沿用2018（waste_report.txt第775—781行）。因此UK与Rest的端点变化混合了新观测及旧数据沿用，不能当作所有地区对2020冲击的即时反应。','', '原统计主要为UK层级报告设计，各国CD&E和C&I方法存在差异；分类到垃圾材料与产生行业既困难也可能主观（Notes!A92）。分解把这些估计当作给定，不能去除分类误差。污泥及疏浚物按干重，有些从湿重转换；生成包括可能出口垃圾（Notes!A95:A96）。','', '总垃圾排除离开处理设施的secondary waste（Notes!A93）。单列玻璃、塑料等是可单独识别材料；残余类别也含同样材料的未识别部分（Notes!A84），所以材料份额变化不等于化学或物理组分全面变化。生成与最终处理位于多阶段流程两端，估计方法和来源不同，中间过程有排除，因此无直接总量对账，也通常不能将某行业生成直接连到其最终处理（Notes!A114；报告第589、771行）。','', '上述广度证据来自逐行业明细核查，不能从总份额直接推出；即使17个行业均有非零端点差异，也不等于它们在同一方向转变或同一行为机制生效。建议政策办公室将原表述改成“总份额变化反映行业内部材料份额变化与垃圾生成行业构成变化的共同结果；各地区、各材料及行业覆盖面须分别核实”。多数、所有、构成敏感、方向反转与构成主导是不同判断；即便总份额和固定标准份额同向，也不能单独支持所有行业普遍改变。','', '## 行业代码索引与重建','', '| NACE原生代码 | 原生描述 |','|---|---|']
 for n,d in zip(naces,ndesc):s += [f'| {n} | {d} |']
 s += ['', '源码仅依赖Python标准库，无网络或外部刷新。运行：', '', '```bash','python /work/out/analysis.py --input-dir /work/input --output-dir /work/out','```','', 'CSV按未预先舍入的双精度计算、17位有效数字写出。报告质量四舍五入到吨，份额/贡献到三位小数；图采用同一结果。run_manifest.json记录全部输入与生成输出哈希（排除源码与清单自身），以及固定参数、筛选状态及行数。']
 (out/'report.md').write_text('\n'.join(s)+'\n',encoding='utf-8')

def make_figure(out,results,requested,desc):
 # Quantitative dot plot: identical common axis in every panel; no bar minimum widths.
 lookup={(r['ewc_code'],r['geography']):r for r in results}
 vals=[r[k] for r in results if r['ewc_code'] in requested for k in ['aggregate_change_pp','standardized_change_pp'] if r[k] is not None]
 extent=max([abs(v) for v in vals]+[0.1])*1.3
 # Nice symmetric limits, 5 tick positions.
 power=10**math.floor(math.log10(extent));extent=math.ceil(extent/power)*power
 width=1200;ph=330;height=160+len(requested)*ph+90;x0=350;x1=990
 def px(v):return x0+(v+extent)/(2*extent)*(x1-x0)
 esc=html.escape
 svg=[f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" viewBox="0 0 {width} {height}" role="img" aria-labelledby="title desc">', '<title id="title">Waste generation share changes, 2010–2020</title>', '<desc id="desc">Aggregate and UK 2010 industry mix standardized share changes for England, UK and Rest of UK. Units: percentage points.</desc>', '<rect width="100%" height="100%" fill="#f8fafc"/>', '<style>text{font-family:Arial,DejaVu Sans,sans-serif;fill:#152c40}.small{font-size:15px}.label{font-size:19px}.value{font-size:16px;font-weight:600}.muted{fill:#566878}</style>', '<text x="46" y="49" font-size="29" font-weight="700">Waste generation: industry mix changes the reading</text>', '<text x="46" y="80" font-size="18" class="muted">2010–2020 · Change in material share of all generated waste · percentage points (pp)</text>', '<circle cx="57" cy="116" r="6" fill="#007f87"/><text x="74" y="122" class="small">Aggregate share ΔS</text>', '<path d="M 340 109 L 347 116 L 340 123 L 333 116 Z" fill="#c15c20"/><text x="357" y="122" class="small">Fixed UK 2010 industry mix ΔS*</text>', '<text x="720" y="122" class="small muted">Dots show signed values; missing ≠ zero</text>']
 for panel,c in enumerate(requested):
  top=160+panel*ph
  svg += [f'<rect x="30" y="{top-12}" width="1140" height="310" rx="8" fill="white"/>',f'<text x="48" y="{top+18}" font-size="22" font-weight="700">{esc(c)} · {esc(desc[c])}</text>']
  for tick in [-extent,-extent/2,0,extent/2,extent]:
   xp=px(tick);svg += [f'<line x1="{xp}" x2="{xp}" y1="{top+46}" y2="{top+247}" stroke="{"#61778a" if tick==0 else "#e0e7ed"}" stroke-width="{1.5 if tick==0 else 1}"/>',f'<text x="{xp}" y="{top+276}" text-anchor="middle" class="small muted">{tick:g}</text>']
  svg += [f'<text x="{px(0)}" y="{top+295}" text-anchor="middle" font-size="13" class="muted">percentage points</text>']
  for j,g in enumerate(GEOS):
   yy=top+76+j*72;q=lookup[c,g]
   svg += [f'<text x="52" y="{yy+6}" class="label">{esc(g.replace("_"," "))}</text>']
   a,b=q['aggregate_change_pp'],q['standardized_change_pp']
   if a is not None and b is not None:svg += [f'<line x1="{px(a)}" y1="{yy-11}" x2="{px(b)}" y2="{yy+12}" stroke="#a4b2bf" stroke-width="1.5"/>']
   for value,dy,color,kind in [(a,-11,'#007f87','circle'),(b,12,'#c15c20','diamond')]:
    yp=yy+dy
    if value is None:svg += [f'<text x="{x1+25}" y="{yp+5}" class="small" fill="{color}">unidentified</text>'];continue
    xp=px(value)
    if kind=='circle':svg += [f'<circle cx="{xp}" cy="{yp}" r="6" fill="{color}"/>']
    else:svg += [f'<path d="M {xp} {yp-7} L {xp+7} {yp} L {xp} {yp+7} L {xp-7} {yp} Z" fill="{color}"/>']
    # Separate label rows, positioned away from points. Full values retained in tables.
    anchor='end' if value<0 else 'start';lx=xp-12 if value<0 else xp+12
    vlabel=f"{value:+.6f}" if abs(value)<0.0005 else f"{value:+.3f}"
    svg += [f'<text x="{lx}" y="{yp+5}" text-anchor="{anchor}" class="value" style="fill:{color}">{vlabel}</text>']
 foot=160+len(requested)*ph
 svg += [f'<text x="46" y="{foot+12}" class="small muted">Source: Defra, UK Statistics on Waste 2026, native ODS generation tables. Author calculations.</text>', f'<text x="46" y="{foot+36}" class="small muted">Rest of UK = UK − England, cell by cell. Fixed mix adjusts waste composition, not population or output.</text>',f'<text x="46" y="{foot+60}" class="small muted">Contrast: {esc(selected_label(requested,desc))}. Direction screen uses a ±0.01 pp practical deadband.</text>','</svg>']
 (out/'figure.svg').write_text('\n'.join(svg)+'\n',encoding='utf-8')
def selected_label(requested,desc):return requested[1]+' (selected using England)' if len(requested)>1 else 'none identified under the fixed rule'
if __name__=='__main__':main()
