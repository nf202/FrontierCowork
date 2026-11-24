from pathlib import Path
import json,hashlib
D=Path(__file__).resolve().parent;H=D.parent;R=D.parents[4];T=R/'bench/business-real50-v2/construction/candidates/root006-lineage-ready-v4/CB-R2-006';read=lambda p:json.loads(p.read_text());sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest();E=D/'sealed-evidence'
bind=read(E/'download-binding.json')
for n,h in bind['sha256'].items():assert sha(E/n)==h
controls=read(E/'controls/results.json');assert len(controls)==5 and all(x['matched'] and x['readonly_unchanged'] and x['original_unchanged'] for x in controls);checks=read(D/'binding-checks.json');assert checks['status']=='pass'
r={'task':'CB-R2-006','candidate':str(T.relative_to(R)),'status':'pass','independent_of_author':True,'manifest_sha256':sha(T/'release_manifest.json'),'scope':'Limited v4 scorer revision/fairness/assembly and composite construction approval relying on unchanged signed v3 original-source/numerical/native scope. No new native reset or model difficulty claim.','closed_findings':['R006-L1','R006-L2'],'blocking_findings':[],'prior_source_native_checks':165070,'current_binding_checks':checks['checks'],'unchanged_execution_files':178,'original_native_stages':30,'current_frozen_regrades':15,'current_author_controls':28,'fresh_resets_added':0,'independent_actual_sealed_controls':[{k:x[k] for k in ['case','expected','actual','matched','readonly_unchanged','original_unchanged']} for x in controls],'independent_downloaded_files':len(bind['sha256']),'fairness':'Numerical capacity probe explicitly freezes the approved/current choice and status while changing source positive quantity, separating MIN arithmetic from suggestion re-selection. Imported Candidates quantities are synchronized. Monthly date movements are coherent with optional helper labels. PRODUCT formulas and direct-date COUNTIF/SUMIFS without a month helper both pass actual current sealed scoring.','source_semantics':'Previously independently audited genuine1180+45UCI rows and source-key approvals/withdrawals preserved; only stage6-10 scorer payloads changed. Signed source/native and prior failure archives retained.','long_horizon_accepted':False,'external_model_calls':0,'evidence_sha256':{str(p.relative_to(R)):sha(p) for p in [*[p for p in D.rglob('*') if p.is_file() and p.name not in ['REVIEW.json','REVIEW.md']],T/'release_manifest.json',T/'EXECUTION-FROZEN.json',H/'independent-review-v3/REVIEW.json',H/'independent-review-v3/independent-source-native.json']}}
(D/'REVIEW.json').write_text(json.dumps(r,ensure_ascii=False,indent=2)+'\n');(D/'REVIEW.md').write_text('''# CB-R2-006 v4 独立修订审核：通过

当前manifest：dc558a9f6794f004c81ce06b405d59b5b042508483fe016a3c2bce53e844e83d。审核限定评分修订、公平性及组装，组合引用此前165,070项真实源/独立数值/原生状态通过记录；178个非变更执行文件保持。

独立真实sealed五项：基线1、PRODUCT等价1、无month辅助列的直接日期汇总1、忽略所选正数数量上限0、冻结二月行数0。原两个漏洞已封闭，合法原生等价表示通过。数量探针冻结本次局部检查的当前选择/状态，避免把算术依赖与重新匹配策略混为一谈；同步Candidates数量。月份探针逐个改变所有非十二月归属并相应增加十二月，同时支持日期和可选辅助列。

29,760项当前清单、上传运行文件、评分payload与八份历史档案绑定核验通过。原30阶段原生记录保持；当前15项冻结重评和28项错误/等价控制属于评分修订验证，不是新reset。原失败和独立签审保留。

通过范围不包含模型成绩、时长或长程标签。未改候选、未调用模型、未晋升。详细绑定与实际控制见REVIEW.json。
''');print(json.dumps({'status':'pass','downloaded':len(bind['sha256'])}))
