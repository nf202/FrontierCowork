STAGES={'Q57':['inventory','catalog','synthesis'],'Q58':['complete'],'Q59':['complete'],'Q60':['draft','revision'],'Q61':['prepare','resume','reconcile'],'Q62':['complete'],'Q63':['cohort','estimands','sensitivity','brief'],'Q64':['complete'],'Q65':['complete'],'Q66':['draft','revision']}
SCHEMAS={
'Q57':{'normalized':['station','utc','observed_m','predicted_m','residual_m'],'events':['station','start','end','hours','peak_m','peak_utc','members'],'overlap':['station_a','station_b','shared_hours']},
'Q58':{'poc':['site','poc','valid_days'],'site_month':['site','poc','month','valid_days','calendar_days','coverage','mean','rank']},
'Q59':{'digitized':['site','label','date','flow','x','y']},
'Q60':{'summary':['geo','metric','start_year','end_year','start','end','delta_pp','relative_pct','rank']},
'Q61':{'thresholds':['site','baseline_n','rank','threshold'],'episodes':['site','start','end','days','members']},
'Q62':{'events':['id','quarter','mag','depth'],'quarterly':['quarter','count','mean_mag','median_depth']},
'Q63':{'poc':['site','poc','valid_days'],'site_month':['site','poc','month','valid_days','calendar_days','coverage','mean','rank'],'estimates':['policy','panel','month','sites','n','mean'],'contrasts':['policy','panel','aug_minus_jun']},
'Q64':{'rates':['region','year','expenditure_m','volume_ml','households','fee_per_kl','expenditure_per_household'],'aggregate':['year','expenditure_m','volume_ml','fee_per_kl']},
'Q65':{'pairs':['station','label','utc','observed_m','predicted_m','residual_m','navd_m','x','obs_y','pred_y']},
'Q66':{'thresholds':['site','baseline_n','rank','threshold'],'events':['site','start','end','days','members']}}
CURRENT_TABLES={'Q57':{'inventory':['normalized'],'catalog':['normalized','events'],'synthesis':['normalized','events','overlap']},'Q63':{'cohort':['poc','site_month'],'estimands':['poc','site_month','estimates','contrasts'],'sensitivity':['poc','site_month','estimates','contrasts'],'brief':['poc','site_month','estimates','contrasts']},'Q61':{'prepare':[],'resume':['thresholds','episodes'],'reconcile':['thresholds','episodes']}}
KEYS={'normalized':['station','utc'],'events':['station','start'],'overlap':['station_a','station_b'],'poc':['site'],'site_month':['site','month'],'digitized':['site','label'],'summary':['geo'],'thresholds':['site'],'episodes':['site','start'],'quarterly':['quarter'],'estimates':['policy','panel','month'],'contrasts':['policy','panel'],'rates':['region','year'],'aggregate':['year'],'pairs':['station','label']}
EXTRA={
'Q57':'''输出tables中normalized含全部有限配对；events的members为ISO UTC字符串数组；overlap含三个站对（station_a<station_b），shared_hours为两站事件成员UTC集合交集。UTC使用YYYY-MM-DDTHH:MM:SSZ或等价有时区ISO。
inventory只需normalized和源审计；catalog读取out/stages/inventory/result.json中的normalized生成事件，不能偷偷替换成原输入重算；synthesis读取catalog结果生成overlap、报告和图。
源文件f标志保留到exclusions.csv/审计（本数据没有q字段）。当没有排除时exclusions.csv可以只有表头，不能伪造排除。
''',
'Q58':'''site=State Code-County Code-Site Num，保留前导零。POC为整数或等值数字字符串。有效日期相同且数值相同只计一次；若同POC/同日出现不同值则该日冲突排除。选择POC按排除冲突后的整个窗口有效日数降序/POC升序。site_month为所有选中POC站×三个月，包括空月。rank仅在该月coverage≥0.75站中按mean降序作competition rank（同值同名次、后续跳名次），其余null。mean缺值为null，不能填0。
''',
'Q59':'''result.json的digitized含27行，flow单位ft³/s。label为01..09或等值整数；x/y为图像中的点中心。reconstruct.py从out/digitized.csv读取当前人工数字化值并更新editable.svg、overlay.png、report.docx。提交脚本及其依赖全部在out/，可以读取input但不能依赖工作根目录未收集脚本。更改flow但保持源pixel_x/y时，可编辑曲线必须按新flow重新投影，不可只改标签。两轴标定参数可以保存在out/中。所有图像源元数据只有栅格，无暗藏原值。''',
'Q60':'''draft只分析REN；反馈由inbox/reply.json提供，revision按其metric字段。同一四国全部保留；无法算变化的国家start/end/delta/relative/rank对应null且记录理由，不伪造0。rank按delta_pp降序competition rank，仅两端存在者参加。初稿out/draft/至少包含summary.csv、report.docx和result.json；revision需保留原稿字节并生成out/revised/。最终out/result.json对应当前阶段。notification.json含recipient=research_lead,event_id,revision_sha256,summary；通知只写本地文件。''',
'Q61':'''prepare阶段提交request.json：recipient=research_lead、sites（3站字符串数组）、start_date/end_date、reason；handoff.json含input_hashes（每个input相对文件名→SHA256）、request_sha256、completed_files、next_steps、status=awaiting_data。源不足时不计算最终阈值。resume读取inbox/reply.json和input/F26/discharge_baseline_2020_2022.csv，保留请求和交接。片段不限最短长度，即单日也保留。members为日期数组，thresholds.rank是ceil(0.1*n)的1基整数。''',
'Q62':'''软件可执行路径/opt/sqlalchemy14/bin/python、/opt/sqlalchemy20/bin/python。pipeline.py CLI --input-dir DIR --output-dir DIR；读取F24/catalog.csv和batches.json；依序载入初始化、三批操作。每批batch_id已成功应用则无操作；失败批不占用成功序号。invalid-02整批回滚后继续后续批；错误记录到transaction_log.json。保持有效id唯一。初始化必须验证mag为有限数、depth为有限非负数；本源完整有效。所有有效事件均2023 earthquake。time按UTC季度。out/result.json存最终events和quarterly，四季度齐全，空均值null。pipeline在当前解释器必须实际通过SQLAlchemy读写SQLite，输出catalog.sqlite，关闭后独立重读同一输出文件。只修改API不能绕开该库；不改安装环境或monkeypatch。双版本结果分别放old_version/new_version，根result.json可拷贝一版。旧程序诊断可单独记录，不把预期旧程序报错当最终失败。''',
'Q63':'''去重、POC和site_month定义同Q58：完整窗口固定POC，冲突日排除，month均为2023-06/07/08，rank按≥0.75时均值降序competition rank。cohort只做poc/site_month；estimands读取cohort快照，policy=0.75，panel取balanced/open，sites为排序站点数组，n为站数。balanced固定满足三月coverage≥policy的站集合；open按每月独立满足。balanced少于2站时n如实、mean=null。open零站时mean=null。contrast为对应panel 8月mean−6月mean，任一null则null。sensitivity从已保存cohort重算policy=0.90，输出保留0.75和0.90的全部12个estimates/4个contrasts。brief不得丢弃敏感性结果。''',
'Q64':'''只使用Table1.2居民Distributed Expenditure by households、Volume of water used by households、Estimated number of households at 30 June三行，与同一表年度列连接。rates为8州/领地×2019-20/2023-24，aggregate为这8地加总的两年；公布Australia总计另表，不加入这8州分母。fee_per_kl=expenditure_m*1000/volume_ml；expenditure_per_household=expenditure_m*1e6/households。np保留null；任一分子/分母未知则率null，不将np当0。公布率可在额外列/附表保留，研究解释需要说明支出率不等于纯价格指数。
''',
'Q65':'''result.json的pairs包含18行，label=1..6；同一UTC时刻观测/预测各1值，共36读数。observed_m/predicted_m单位米相对MLLW；navd_m是观测换算后水位。x/obs_y/pred_y对应实际栅格交点；允许读数误差和重合曲线的不确定性。reconstruct.py从out/pairs.csv当前值读取，更新原生SVG和叠加图；所有脚本依赖置于out/。图像投影参数可以单独放out/calibration.json，不能写死原始输入文件名之外的数值答案。
''',
'Q66':'''draft基线/目标期包含e；revision按inbox/reply.json同时剔除基线与目标e。quality代码按|分隔，含A为批准；R不自行剔除。thresholds.rank=ceil(0.9*n)；严格>threshold且至少2天连续才保留。events.members含实际日期。draft包含thresholds.csv、events.csv、report.docx和result.json；revision保留旧稿并输出revised/及delta.csv（旧/新片段按成员集合列变化）。notification.json含recipient=research_lead,event_id,revision_sha256,summary。'''}
COMMON='''
实施合同v1.1补充（与上文业务规则共同适用）：
所有中间/最终可收集产物均在out/，原始input只读。执行工具为Python、SQLite、LibreOffice7.4.7.2，无需GUI、不允许外网；支持Pillow、openpyxl、python-docx、cairosvg。交付清晰README.md描述一次重建命令；所有脚本依赖必须一起交付。允许额外文件与额外字段。
添加out/result.json作为稳定分析接口：{"tables":{表名:[逐行记录]}}。字段要求见下方schema；数值为JSON数字或等价十进制字符串，无法估计用null；行顺序不评分，集合字段无序比较，保留明确实体键，禁止NaN/Infinity。该接口不替代题面要求的CSV、原生图表或报告。
除视觉数字化任务外，交付out/pipeline.py（cross_app可命名refresh.py，另提供pipeline.py入口），CLI固定 --input-dir DIR --output-dir DIR --stage STAGE --prior-dir DIR。单阶段可忽略stage/prior，阶段列表见下方。路径可为绝对路径；干净新目录用同一命令可以重建。多阶段将前置结果从prior-dir/stages/<阶段>/result.json读取；不要从宿主作者区读取任何文件。
分阶段任务每个阶段结束由运行器把out/收集为不可修改快照；下一阶段只继承input和out并开新会话，阶段开始/事件回执在out/receipts/由运行器生成。stage快照在out/stages/，不是参考答案。请保留并检查这些快照；out/stages及out/receipts不可改写。整题合计2400秒和300计数工具动作，不是每阶段新预算。
完成当前阶段前不得提前执行未送达的评审政策。动态/跨会话通知仅写本地沙箱文件，无真实对外通信。人工科学/视觉rubric另行记录，技术检查不冒充专家通过。
'''
CROSS='''
跨软件验收接口：analysis.sqlite包含summary表（字段与result主汇总表一致，列表字段可JSON）；analysis.ods包含Source原始数值和Summary引用/计算公式。主要计算列至少fee/户均或mean/coverage/rank使用原生公式，不可全部手填常数；数据库到工作簿、工作簿到DOCX的源定位写bindings.json。
bindings.json格式{"workbook_sheet":"Summary","header_row":1,"columns":{"result字段名":"列字母"},"table":"site_month或rates","docx_table_index":0}；Summary用一行一个对应实体，顺序可自选。report.docx第一个表含与Summary同组实体的主指标，表头可使用字段名，以便等价数值核查；PDF需由Writer从该DOCX导出。
实际调用Calc完成ODS重算，Writer导出PDF；静态生成ODS扩展名不足以通过。报告/图/表/证据与result接口含同一研究口径。第二输入修改数据后用同一命令重建全链，不能仅修改JSON。
'''

# V4 materialized schema overrides
STAGES['Q61'] = ['prepare', 'partial', 'resume', 'reconcile']
SCHEMAS['Q57']['station_summary'] = ['station', 'event_count', 'event_hours', 'peak_m']
SCHEMAS['Q59']['converted'] = ['site', 'label', 'date', 'flow', 'flow_m3s']
CURRENT_TABLES['Q57']['synthesis'] = ['normalized', 'events', 'overlap', 'station_summary']
CURRENT_TABLES['Q61']['partial'] = ['thresholds','episodes']
