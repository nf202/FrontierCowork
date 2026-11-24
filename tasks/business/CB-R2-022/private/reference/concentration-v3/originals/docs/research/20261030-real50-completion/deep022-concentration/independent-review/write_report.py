from pathlib import Path
import hashlib,json
R=Path('/Users/xfz/enisia/CoworkAgent');D=Path(__file__).resolve().parent;T=R/'bench/business-real50-v2/construction/candidates/root022-concentration-ready-v1/CB-R2-022';E=D/'sealed-evidence';read=lambda p:json.loads(p.read_text());sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
binding=read(E/'download-binding.json')
for n,h in binding['sha256'].items():assert sha(E/n)==h,n
image=read(E/'control-image-binding.json')
for n,h in image['source_context_sha256'].items():assert sha(T/'steps/stage-06/tests'/n)==h,n
controls=read(E/'controls/results.json');assert len(controls)==4
for c in controls:
 assert c['readonly_unchanged'] and c['original_unchanged'] and c['image']==image['image_id']
 for area,entries in c['input_sha256'].items():
  for n,h in entries.items():assert sha(E/'controls'/c['case']/area/n)==h,(c['case'],area,n)
source=read(D/'independent-source-native.json');assembly=read(D/'assembly-checks.json');assert source['status']==assembly['status']=='pass'
findings=[{'id':'R022-1','severity':'blocking','case':'freeze_other_alias_counts','expected':0,'actual':1,'description':'All Panel observed_rows and Membership may_rows/june_rows/july_rows/common_observed fields outside SUP-0114 can be replaced with correct cached constants and still receive full credit. The only source-month probe targets SUP-0114, leaving other aliases unable to respond to edited source months.','resolution':'Perturb Source month allocation across the population and verify every Panel/Membership count and dependent scope/summary. Preserve disclosed common-population semantics and avoid testing an undefined empty cohort.'},{'id':'R022-2','severity':'blocking','case':'freeze_other_scope_flags','expected':0,'actual':1,'description':'48 sensitivity ShareBridge included flags can be frozen at baseline values and still receive full credit. The control leaves SUP-0114 and the first eligible alias used by the scorer dynamic. Other human exclusions would change totals but leave incorrect row inclusion/contribution.','resolution':'Exercise additional/all manual exclusion flags with deterministic nonempty batches and verify all sensitivity included flags, monetary contributions, denominators and share effects. Accept equivalent formulas.'}]
report={'task':'CB-R2-022','candidate':str(T.relative_to(R)),'status':'needs_fix','independent_of_author':True,'reviewed_manifest_sha256':sha(T/'release_manifest.json'),'reviewed_execution_frozen_sha256':sha(T/'EXECUTION-FROZEN.json'),'scope':'Independent full construction review: genuine raw source projection, Fraction reference, actual author/nop/reset outputs, semantic reference handoff and screenshot, package bindings, and independent sealed scoring controls.','blocking_findings':findings,'source_native_checks':source['checks'],'source_native_status':source['status'],'assembly':assembly,'native_stages':{'author':6,'nop':6,'reset':6,'rewards':'1/0/1 for every stage'},'author_controls':19,'independent_actual_sealed_controls':[{k:c[k] for k in ['case','expected','actual','matched','readonly_unchanged','original_unchanged','image']} for c in controls],'downloaded_independent_files':len(binding['sha256']),'control_evidence_scope':'Actual Docker scoring on frozen native output copies; mutation fixtures refresh their trusted-current snapshots and exports consistently. These are not fresh application resets or model runs. Original native evidence remains unchanged.','source':{'origin':'Rushmoor Council published spending, May/June/July 2026','rows':1221,'aliases':385,'common_observed_aliases':50,'licence':'OGL v3 with attribution; derived supplier aliases are not verified legal companies','projection_sha256':source['source_sha256'],'commission':'Constructed concentration/cohort/sensitivity/share-decomposition requests; underlying source transactions genuine.'},'semantic_review':{'reference_handoffs':'Reviewed actual author/reset stages3–6; correct distinction between original data and constructed commission, missing observations and zero, aliases and legal suppliers, Full/Cohort/Sensitivity, historical exclusion and descriptive not causal conclusions.','source_counterexample':'SUP-0004 May1453.90 to July1581.53 increases while share falls 0.00104662613991653 to0.000664759576343119; source locators SRC-01:54, SRC-03:82, SRC-03:353.','screenshot':'Viewed real stage2 native preview: positive/negative service bars, GBP axis, Legal focus and readable labels; bytes retained through extension. No new chart claim for spreadsheet-only extension.','limitation':'The scoring script checks a nonempty handoff, not its semantic correctness. This independent review covers actual reference/reset handoffs; future model handoffs still require semantic review.'},'reviewer_correction':'Initial generic inherited-review byte comparison incorrectly included the CURRENT construction-review.json. The candidate correctly clears old approval to needs_review with no accepted features. This is expected, not a candidate defect; initial reviewer output preserved.','long_horizon_accepted':False,'features_accepted':[],'external_model_calls':0,'candidate_or_canonical_edits':False,'evidence_root':'workspace'}
files=[p for p in D.rglob('*') if p.is_file() and p.name not in ['REVIEW.json','REVIEW.md'] and '__pycache__' not in p.parts]
files += [T/'release_manifest.json',T/'EXECUTION-FROZEN.json']
report['evidence_sha256']={str(p.relative_to(R)):sha(p) for p in sorted(files)}
(D/'REVIEW.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n')
(D/'REVIEW.md').write_text('''# CB-R2-022 独立构造审核：needs_fix

候选：root022-concentration-ready-v1。两处评分漏检阻塞整体通过，保留失败证据。

| 独立实际 sealed case | 预期 | 实际 |
| --- | --- | --- |
| 原生基线 | 1 | 1 |
| 等价 share 分解公式 | 1 | 1 |
| 固定其他 alias 观测计数 | 0 | 1 |
| 固定其他 sensitivity included 标志 | 0 | 1 |

1. **R022-1**：除 SUP-0114 外，Panel observed_rows 与 Membership 三个月计数/common_observed 全部可固定为缓存值，仍得1分。Source 月份探针只命中一个 alias，未覆盖其他行。应对月份归属作全量或充分覆盖的扰动，并核验所有计数、范围及下游；避免引入未定义的空 cohort。
2. **R022-2**：除 SUP-0114 和评分器首个 eligible alias 外，48 个 sensitivity ShareBridge included 标志可固定，仍得1分。应以非空分组改变其他 manual_excluded 标志，核验全部 included、贡献、分母和份额分解，保持等价公式可通过。

来源和结果独立检查 322,906 项通过：原始 Rushmoor 三个月 1,221 行、385 个派生 alias、50 个 common-observed alias；独立 Fraction 数值参考、所有原生阶段产物、CSV、人工保留内容和历史文件一致。真实源为 OGL v3；分析委托为明确标注的构造需求。SUP-0004 的金额由 1,453.90 增至 1,581.53，但份额下降，交接中的解释与原始行一致。

组装核验 4,539 项通过，原 stage1/2 字节未改，四份归档逐成员及实际执行文件 SHA 已对照。初次检查将当前 construction-review.json 误纳入旧审批逐字保持规则；候选实际正确重置为 needs_review，已修正审核器假设并保留初次结果。

作者真实应用 author/nop/reset 各6阶段，结果逐阶段1/0/1；19项作者控制符合预期。独立4项实际 Docker 封闭评分的162个文件已SHA回收；变体使用冻结产物和同步可信快照 fixture，评分输入只读、原始执行证据未变。该测试不冒称新应用reset或模型运行。

已查看 stage2 原生截图并核对延伸阶段保留：GBP 服务条形图、正负金额及 Legal 焦点清楚。独立语义审阅覆盖实际 author/reset 交接；评分器仅要求 handoff 非空，后续模型交接仍需语义审核。

本题只使用 LibreOffice Calc，不宣称多软件；六阶段不构成长程20分钟实测，也不自动证明需求确认。特征接受列表仍为空。审核未调用外部模型、未修改候选或 canonical，未晋升。

详细 SHA 绑定及复现文件见 REVIEW.json、independent-source-native.json、assembly-checks.json、sealed-evidence/controls/results.json。
''')
print(json.dumps({'status':report['status'],'files_bound':len(files),'downloaded':report['downloaded_independent_files'],'assembly_checks':assembly['checks']}))
