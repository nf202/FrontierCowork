from pathlib import Path
import json,hashlib
R=Path('/Users/xfz/enisia/CoworkAgent');D=Path(__file__).resolve().parent;H=D.parent;T=R/'bench/business-real50-v2/construction/candidates/root022-concentration-ready-v3/CB-R2-022';E=D/'sealed-evidence';read=lambda p:json.loads(p.read_text());sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
for n,h in read(E/'download-binding.json')['sha256'].items():assert sha(E/n)==h,n
b=read(E/'control-image-binding.json')
for n,h in b['source_context_sha256'].items():assert sha(T/'steps/stage-06/tests'/n)==h,n
rows=read(E/'controls/results.json');assert len(rows)==5
for c in rows:
 assert c['matched'] and c['readonly_unchanged'] and c['original_unchanged'] and c['image']==b['image_id']
 for area,entries in c['input_sha256'].items():
  for n,h in entries.items():assert sha(E/'controls'/c['case']/area/n)==h,(c['case'],n)
assembly=read(D/'binding-checks.json');assert assembly['status']=='pass'
prior=read(H/'independent-review/REVIEW.json')
r={'task':'CB-R2-022','candidate':str(T.relative_to(R)),'status':'pass','independent_of_author':True,'reviewed_manifest_sha256':sha(T/'release_manifest.json'),'scope':'Limited scorer v3 revision plus composite construction/assembly review. Original source/native/reference review reused with108 unchanged execution files and prior evidence identities checked.','original_blockers_closed':['R022-1','R022-2'],'blocking_findings':[],'assembly':assembly,'original_native_stages':18,'frozen_native_regrades':12,'author_wrong_or_equivalent_controls':22,'fresh_resets_added':0,'independent_actual_sealed_controls':[{k:c[k] for k in ['case','expected','actual','matched','readonly_unchanged','original_unchanged','image']} for c in rows],'downloaded_independent_files':len(read(E/'download-binding.json')['sha256']),'prior_source_native_checks':prior['source_native_checks'],'source_native_status':'pass, unchanged raw sources, native output evidence and original stage1/2 retained','semantic_review':prior['semantic_review'],'feature_scope':prior['assembly']['feature_scope'],'long_horizon_accepted':False,'features_accepted':[],'external_model_calls':0,'candidate_or_canonical_edits':False,'evidence_root':'workspace','control_scope':'Real isolated Docker scoring using original native output copies, with mutated outputs/CSV/current trusted snapshots prepared consistently as fixtures. No new application reset or model run.','version_directory_note':'private/validation/concentration-v2 is a retained directory name. Its summary,revision-v3-build,archive-bindings,current scorer contexts and READY all bind actual v3 bytes; no implied v2 run.'}
files=[p for p in D.rglob('*') if p.is_file() and p.name not in ['REVIEW.json','REVIEW.md'] and '__pycache__' not in p.parts]+[T/'release_manifest.json',T/'EXECUTION-FROZEN.json',H/'independent-review/REVIEW.json',H/'independent-review/independent-source-native.json',H/'READY-FOR-INDEPENDENT-REVIEW-v3.json',H/'revision-v3/download-binding.json']
r['evidence_sha256']={str(p.relative_to(R)):sha(p) for p in sorted(files)}
(D/'REVIEW.json').write_text(json.dumps(r,ensure_ascii=False,indent=2)+'\n')
(D/'REVIEW.md').write_text('''# CB-R2-022 v3 独立限定修订及组合审核：PASS

候选 root022-concentration-ready-v3。R022-1、R022-2 已关闭，无阻塞项。

| 独立实际 sealed 对照 | 预期 | 实际 |
| --- | --- | --- |
| 原生基线 | 1 | 1 |
| 独立等价份额分解公式 | 1 | 1 |
| 其他 alias 观测计数固定 | 0 | 0 |
| 其他 sensitivity included 标志固定 | 0 | 0 |
| 19 个每月各一行 alias 的六月计数固定 | 0 | 0 |

两方向全人口月份轮换覆盖非均匀月计数；两个 cohort 分组将月份集中到五月，覆盖原轮换无法检出的均匀计数，并保持另一组有效 cohort。两个非空 scope 翻转分组覆盖全部50个人工决定，包括恢复原排除alias。独立检查确认19个均匀计数alias及全部50个scope决定受到覆盖。

8,467 项组装、执行差异、原审核证据、实际控制输入及七份归档成员检查通过。108 个非变更执行文件保持一致；变动限于 stage3–6 的评分镜像及根目录对应最终评分副本。新 manifest 与 EXECUTION-FROZEN 均吻合。

原18个原生 author/nop/reset 阶段及先前322,906项独立来源/数值/产物检查保留；新12个冻结原生重评和22个作者错误/等价控制符合预期，不称为新reset。独立五项实测201个文件已SHA回收，评分输入只读、原始证据未改。变体可信快照为受控fixture，不冒称新原生执行或模型结果。

原来源为真实 Rushmoor 公开支出记录，委托与多轮规则明确标注为构造。实际参考交接和截图语义沿用原独立审阅；未来模型交接仍需语义审阅。仅使用 LibreOffice Calc；未增加长程实测或其他特征验收声明。

private/validation/concentration-v2 为沿用目录名，内部 revision-v3-build、summary、archive-bindings 与新评分器都绑定实际v3内容；旧失败审核保留。未修改候选/canonical、未调用外部模型、未晋升。

详细证据见 REVIEW.json、binding-checks.json 和 sealed-evidence/controls/results.json。
''')
print(json.dumps({'status':r['status'],'bound_files':len(files),'downloaded_files':r['downloaded_independent_files']}))
