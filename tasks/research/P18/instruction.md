# P18：PM2.5 仪器选择、覆盖研究与跨资源同步

你使用现有原生模板构建纽约州夏季监测研究。请完成仪器选择和月覆盖统计，向研究负责人交付可继续调整的分析簿及可编辑简报，说明采样口径、覆盖门槛与留一站政策对可比较站点和排名的影响。数据是真实 EPA 冻结观测；委托、初始模板、保护约定及情景政策为作者构造，并非 EPA 建议。

只使用 `/work/input` 的材料，交付至 `/work/out`。在模板 `project/analysis.ods` 和 `project/report.docx` 上开展分析；按 `project/protected.json` 保留 Protected 工作表的指定值、公式、批注、命名区域、RetainedStamp、报告页眉、书签、批注及锚定文本。两份已有 ResearchChart 图保持标题与图类型，更新真实数据引用、Word 图缓存及嵌入工作簿，可调整大小位置。允许重新组织未保护分析区，不可用空白文件替换。

研究口径：州36、参数88101、2023-06-01至08-31（92天），Pollutant Standard=PM25 24-hour 2012，Sample Duration=24-HR BLK AVG，Event Type=None，Observation Percent≥75，单位 Micrograms/cubic meter (LC)。同站/POC/日相同数值合并；不同值冲突则排除该 POC 日并登记。按排除冲突后的全窗口合格日期数选择每站一个固定 POC，并列取数值较小者，不可逐月或逐日换仪器。POC 是仪器区分码，不是质量分。站号保留前导零。

每个选中站必须列出三个自然月，包括空月。月均只用有效日，不补零；覆盖率=有效日/当月日数。基准只有 coverage≥0.75 且均值有效的站月参与当月均值降序竞争排名（同值同名次，随后跳位）；其余仍列示，排名缺失。另独立比较 24 HOUR 采样口径，沿用其他过滤与全窗口 POC 规则，说明其覆盖与可比性，不能把两种时长合并成更多监测日。全部属于描述研究，不据此作健康风险、因果或监管达标结论。

情景工作簿首次用 `scenario_policy.json` 初始化 `Policy!B2`（coverage_threshold，0–1）与 `Policy!B3`（excluded_site，可空）。情景 Summary 保留全部基准站月；mean 始终为实际月均，eligible 表示达到当前阈值、未被留出且均值有效；仅 eligible 排名，plotted_mean 仅 eligible 时为均值，否则缺失。留出站不等于数据无效。两份情景原生图使用 plotted_mean，保留全部 site/month 类别，缺失不得画成零。简报应解释当前选择、排名及不确定性。

分析簿的 mean、coverage、rank、eligible、plotted_mean 必须有原生公式和真实数据依赖，并用 Calc 重算。以重算结果更新独立 DOCX 中的可编辑主表和已有图、嵌入数据，Writer 导出 PDF。基准图展示 mean，情景图展示 plotted_mean；图文必须与当前政策一致。可增加便于阅读的辅助图，但不代替已有原生图。原图可通过公式辅助表或等价引用链关联实际研究数据；辅助图数量及对象顺序不限，验收按保留对象关系定位原图。

交付基准 `analysis.ods, report.docx, report.pdf, result.json, bindings.json, evidence.csv, exclusions.csv`；`scenario/` 中交付同名 ODS/DOCX/PDF/result/bindings，以及反映当前政策的 evidence.csv。另交付 `refresh.py` 及所有依赖、README.md。不要求数据库、特定程序语言或唯一布局。

`result.json` 是稳定数值接口，结构与字段见 `output_schema.json`。等价十进制字符串和数字均可，布尔可用 true/false 或0/1，缺失用null，不能NaN（Word 主表等展示面可把缺失显示为空白、—、N/A 或“缺测”，r2 说明）；表和行顺序不评分。均值容差0.01 µg/m³，coverage容差1e-6，排名/天数需准确。`bindings.json` 说明 Summary 实际工作表名、表头行（1起）、字段到列字母的映射、表名及 DOCX 主表序号（0起）：例如 `{"workbook_sheet":"Summary","header_row":1,"columns":{"site":"A"},"table":"site_month","docx_table_index":0}`，须补齐全部主表字段。字段别名、等价单位及布局允许，但应提供明确映射。可选 `data_range`（如 `N1003:U1035`）仅指定数据行，不含表头；省略时按表头后至实际使用区域读取。没有额外的A起始列或1000行限制。Word图以公式引用的工作表/范围为准，嵌入簿活动页、起始列及说明页不限。图类别可用明确的站号和月份标签，分隔符不限；也可将站号放在类别、月份放在系列名称中。系列数量不评分，验收联合类别、系列名称及实际引用核对全部站月与指定指标，不得遗漏、重复或把缺失画零。合法表达若自动解析不支持，应转交评阅归一化，不能当作求解失败。

单位不变量是相同站月、相同指标的物理量一致；转换单位不改变 POC、天数、入选、缺失或排名，全部误差在规范单位中比较（均值0.01 µg/m³、覆盖率1e-6）。`bindings.json` 可选 `units` 按实际数值载体分别声明字段单位：`result`、`workbook`、`docx`、`calc_chart`、`word_chart`（缓存）、`word_embedded`（实际引用单元格）。每项形如 `{"mean":"mg/m³","plotted_mean":"mg/m³","coverage":"%"}`，只列该载体使用的字段；未声明字段沿用均值 µg/m³、coverage 比例0–1。示例：`{"units":{"workbook":{"mean":"mg/m³"},"docx":{"mean":"mg/m³"},"calc_chart":{"mean":"mg/m³"},"word_chart":{"mean":"mg/m³"},"word_embedded":{"mean":"mg/m³"}}}` 可让稳定 JSON 保持规范单位，原生表图用 mg/m³。支持 SI 质量浓度 g/m³、mg/m³、µg/m³（ug/m3、μg m^-3 等同义写法）、ng/m³，覆盖率支持 fraction 或 %；所有表、图、嵌入数据及每次刷新独立归一化。映射描述数值实际单位；仅改变显示格式（例如Calc百分比格式）不改变底层数值单位。单位须在交付表图中清楚标注，缓存与实际编辑数据各自正确且物理等价。不同系列单位、其他明确声明或布局若自动接口不能表示/可靠识别，沿用 UnsupportedRepresentation 转交原语义评阅，不强记技术错误，也不自动通过；评阅仍核对实际单位、误差、缺失、全实体关系与传播。无需新增文件、固定排版或更高精度。

证据台账至少有 claim_id,claim,source_ref,locator,extracted_value,unit,time,fact_or_inference；指向实际源行或工程单元格，分开事实、计算、推断和局限。排除台账记筛选、重复、冲突和未选 POC 原因；没有冲突也应如实说明，不可虚构。研究负责人需要知道哪些结论依赖覆盖/选择规则。

提供一次重建命令：`python3 out/refresh.py --input-dir /work/input --output-dir /work/out`。保存用户对情景政策两格的修改后，`--mode scenario` 必须读取当前情景工作簿政策、重算并同步其 JSON、表、图、PDF和证据，保持全部基准产物字节不变；不能读初始默认值覆盖用户编辑。恢复阈值0.75、清空留出站后应恢复基准入选规则；重复刷新语义不变。完整重建也保留已有情景政策。验收会在副本编辑政策、改变一条合格日的 Observation Percent 为50并打乱输入行，以验证全窗口重新选择和上下游传播。变化后的简报须仍符合证据，无法估计时给条件结论。工具和依赖均须随交付或在镜像中已有。

评分公开业务锚点见 `rubric.json`：科学论证、对象保留与同步、可读性各0–3，均至少2且无实质否决。技术诊断不等于专业通过。不以措辞或颜色白名单评分，合理替代解释、排序和排版公平接受。

整题统一执行预算：累计最多5400秒Agent实际执行时间、600次不同的工具执行动作，包含全部阶段，不按阶段重置。工具动作以实际工具执行项计数，包括命令、文件修改、图像查看及其他工具调用；同一动作的开始和完成只算一次。第600次动作允许完成，观察到第601次动作才判动作预算耗尽。镜像构建、宿主排队、环境准备和收集时间不计Agent执行预算。请在预算内完成研究及交付；实际耗尽属于有效未完成，缺失或损坏计数遥测属于运行无效。
