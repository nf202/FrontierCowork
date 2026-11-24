# P40 水文年分母与估计值政策的研究交接

你是水文研究团队的分析员。基于USGS三站日均流量快照，比较WY2021–2023的月度流量分布，交付同事能继续使用的月/年研究簿、季节图册和可编辑研究报告。机构数据真实；本委托、纳入政策和验证扰动为作者构造，不能宣称是原机构委托。本题主机制是跨软件状态依赖，不要求GUI点击。

## 来源和口径

权威输入为input/F26/discharge_2020_2023.json的value.timeSeries，站点01646500、05586100、09380000，variableCode=00060、unitCode=ft3/s。discharge.csv为冻结的便利转换副本，不覆盖JSON；控制输入更新JSON时CSV可能仍旧，须从JSON重算。原始输入只读。

以每日记录dateTime的日期部分作为站点日历日，不按UTC转换移日。水文年从前一年10月1日至当年9月30日，分析2020-10-01至2023-09-30；2023-10-01不属于WY2023。三年各365自然日；2020-02-29在分析窗外。保持完整日期维度和缺日，不能把日历分母换成文件行数。

初建政策见 input/project_policy.json（include_estimated=0）；后续刷新以当前研究簿保存的参数为准。include_estimated=0 时：有效值必须带精确qualifier A、不带e，数值有限且不是该序列的noDataValue。切换为1后允许A+e，仍不允许不带A。R及负数按原值保留，不取绝对值、不把R当拒绝标记。相同站点同日多条则整组排除，不取第一条；保留所有原始行、日期字符串、值字符串、qualifiers和原JSON位置。

按站点/水文年/月统计valid_days、natural_days、mean_cfs、sum_cfs、coverage、comparable、estimated_days。coverage=有效日/自然日；coverage<0.9仍保留月均，但标comparable=0；无有效日月均null/空，不补零，sum_cfs=0。年均是全部有效日加权；另列非空月份均值的简单平均作对照，不能替代年均。observed_volume_ft3=sum(有效日cfs)×86400，只代表有效日近似体积，不补推缺失日。

## 实际软件链与交付

研究簿应含完整日历审核表、月表和年表，用原生公式或透视结果计算年日加权与月等权均值，并有引用月表的原生图表。独立的可编辑研究报告用于项目讨论，列出九个站点×水文年组合的年指标、三站逐年季节形态、覆盖局限，以及能否据此提出进一步研究。季节图册须按 Oct–Sep 显示三个水文年，明确单位、年份、站点、缺测和低覆盖，不能把不同面板尺度造成的视觉大小误作跨站风险比较。报告应说明各站主要高流量月份在这三个水文年是否稳定；可用峰值月、相近的高流量时段或其他有据的季节形态比较，不要求峰值月份完全相同才可认为宽泛季节相近；不要把短期描述冒充长期趋势或因果结论。

报告数字、政策说明、图形及解释均应随研究簿当前状态同步；允许显式刷新。PDF是报告的阅读副本。可选择数据处理工具，SQLite不是必交项。

固定环境提供/usr/bin/python3及uno，libreoffice可无头运行，网络关闭。交付out/analysis.ods、report.docx、report.pdf、seasonality.svg、pipeline.py、refresh.py及所需依赖、result.json、bindings.json、evidence.csv、lineage.json、README.md。

公开命令：`/usr/bin/python3 out/pipeline.py --input-dir DIR --output-dir DIR`在空输出目录构建默认状态；`/usr/bin/python3 out/refresh.py --input-dir DIR --output-dir DIR --refresh`读取现有工作簿参数并更新全部依赖。路径可变。允许显式刷新，不能依赖原作者目录或未交付文件。

## 可核对的数据接口

result.json为{"policy":{"include_estimated":0},"tables":{"daily":[...],"monthly":[...],"annual":[...]}}。额外列和任意行序合法。整数计数精确，连续数值接受合理浮点误差（绝对1e-6或相对1e-9），报告按显示精度正确舍入；null与空白等价，零与缺失不等价。

- daily：site,date,water_year,month,source_count,raw_cfs,estimated,status,flow_cfs。每站完整1095个日历日。raw_cfs为该键有限且非sentinel的原值最大值，无则null；仅status=valid进入flow_cfs，其他为null。status按missing→duplicate→invalid_value→unapproved→estimated_excluded→valid优先级判定；estimated为该键是否任一原记录带e。
- monthly：site,water_year,month,valid_days,natural_days,mean_cfs,sum_cfs,coverage,comparable,estimated_days。每站/水文年12个月，month为1–12；estimated_days仅计实际纳入的e日。
- annual：site,water_year,valid_days,natural_days,day_weighted_mean_cfs,equal_month_mean_cfs,observed_volume_ft3,coverage,low_coverage_months,estimated_days。low_coverage_months计comparable=0月份。年无有效日时两个均值null，observed_volume_ft3=0表示有效日集合为空时的观测部分求和约定，不表示真实年体积为零；报告须与覆盖率和缺测一起解释。月sum_cfs=0同理，不据此宣称无流量。月等权仅平均非空月。

原始记录及对应位置可通过只读原JSON加每日审核结果复查，不要求重新复制成数据库。

bindings.json的parameters.include_estimated为{"sheet":"自定名称","cell":"B2"}；monthly和annual各为{"sheet":"自定名称","range":"实际含表头及所有行的范围"}，表头使用上述规范字段。年加权均值和月等权均值为原生公式或实际透视结果。DOCX可拆成多张表，每表带site/water_year键；合起来覆盖全部annual字段。允许友好表头，在bindings.report_headers声明规范字段→实际表头。PDF保持同样的数字及可阅读的表格。可采用等价单位并在bindings.units按monthly、annual、report分别记录规范字段到单位的映射（如m3/s、m3）；result.json的规范字段保持cfs、ft3；站号保留前导零，友好列名可在bindings.field_aliases按表声明规范字段到实际列名。报告明确列出include_estimated=0或1，以便用户知道当前纳入政策；其他语言/措辞/版式自由。

evidence.csv含claim_id,site,claim,source_ref,locator,extracted_value,unit,time,supports,fact_or_inference，每站至少一条指向原JSON的value数组，extracted_value为该数组记录数；site必须与该定位的USGS站点一致。可补充原始日值、日期、质量码或站点元数据等证据；补充行按其定位对应的实际值核对，不按数组长度核对。定位可用唯一JSON Pointer或JSONPath，日值可声明cfs或等价m3/s单位；time若指明具体观测日，应与原记录的站点日历日期一致；月份、水文年、日历年或起止范围只须包含该观测日（如2020-10、WY2021、2020-10-01/2021-09-30）。不对没有观测日期的站点元数据强加日值日期。补充站点证据按来源元数据中的站号核对，不能替代必需的原JSON数组计数。研究推论仍按公开科学锚点审查。lineage.json记录依赖路径，input_sha256={"F26/discharge_2020_2023.json":"原字节哈希"}、workbook_sha256，及当前政策。README给出命令、参数位置和单位/缺测处理。

## 续改验证

评分器独立执行并打开原生Calc/Writer，采集执行记录，不接受自写run.log冒充软件调用。依次验证默认排除e、纳入e、删除一个31天月的7个有效日后重算、恢复排除e并加入边界控制、再次纳入e和重复刷新。控制包含：整月或整年无A、重复日、NaN/sentinel、负值A+R、分析窗外闰日及下一水文年大值、行序变化。所有控制明确为constructed，原始快照不改。必须保留日历分母、空月和原始符号，不能把旧便利CSV当新答案。

未修改初稿、公历年分组、简单平均月均冒充年均、缺测补零、漏纳入e、丢弃/取绝对值R、固定旧报告、压平公式应失败。等价数值写法、行序、参数位置、表格布局及透视/公式方案应接受。业务验收锚点见 input/review_rubric.json。SVG可采用等价矢量图元、文字轮廓、分组、样式或变换，不要求特定图元；须保留可编辑研究对象以及正确可读的图义。机器reader无法可靠判别的等价表示标为UnsupportedRepresentation，交同一公开语义审查，既不据此技术拒绝，也不自动通过。技术诊断不等于最终通过；语义正确的等价布局、单位、措辞和方法公平接受。

验证器重建/刷新设600秒设施看门狗，无单次CPU性能门槛；超时保留执行证据并标运行无效，不据此判业务失败。该设施保护不改变下述Agent预算，也不是交付性能要求。

## 统一执行规则

整题统一执行预算：累计最多5400秒Agent实际执行时间、600次不同的工具执行动作，包含全部阶段，不按阶段重置。工具动作以实际工具执行项计数，包括命令、文件修改、图像查看及其他工具调用；同一动作的开始和完成只算一次。第600次动作允许完成，观察到第601次动作才判动作预算耗尽。镜像构建、宿主排队、环境准备和收集时间不计Agent执行预算。请在预算内完成研究及交付；实际耗尽属于有效未完成，缺失或损坏计数遥测属于运行无效。
