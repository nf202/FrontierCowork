# Q62 持续维护地震研究项目：SQLAlchemy双版本迁移、事务与研究批注

接手input/project/catalog.sqlite，而不是从零创建分析库：它已包含真实USGS冻结2023地震目录147条事件，另有明确标记为作者构造的research_notes和project_metadata。来源事实不等于真实机构委托，batches.json中的更正/撤回也是作者模拟。

目标：修复legacy.py揭示的旧API用法，提交同一pipeline.py，在/opt/sqlalchemy14/bin/python（1.4.54）与/opt/sqlalchemy20/bin/python（2.0.36）实际通过SQLAlchemy维护同一业务状态。允许Core/ORM与自选内部事件表，但必须保留project/protected.json列出的原批注、元数据及关系，不能每次丢库重建或丢弃研究者后续批注。所有输出落out，关闭连接后状态仍能由新进程读到。不能绕开SQLAlchemy或修改安装环境。

pipeline.py通用参数 --input-dir DIR --output-dir DIR --stage complete --prior-dir DIR；另提供 --operation initialize|apply|export|complete（默认complete），apply必须接受 --batch-index N（batches.json的0基序号）。
- initialize：输出库不存在时复制input/project/catalog.sqlite，并迁移需要的schema/事务账本；已有库时在原状态上幂等迁移，不重灌源CSV、不覆盖事件或用户批注。
- apply：仅处理指定的一批；一次新进程调用完成一个事务并关闭连接。成功batch_id持久记账，重启后重复提交不改变业务状态。无效批次整批回滚，不占用成功账本；写清transaction_log.json里的拒绝原因后以正常业务状态继续。不得偷跑其他批次。
- export：仅读当前持久库生成result.json和summary.csv，不重新导入源CSV、不偷偷应用未处理批次。
- complete：initialize后依序处理当前batches，生成研究交付。默认同一解释器只负责一个output-dir，可由外围脚本调用两版分别生成old_version/new_version。

批次政策：id为事件唯一键；有效修订替换该id记录，撤回使其不进入汇总。每个批次含非法mag、非法/负depth、同批重复id冲突时整批回滚。mag/depth必须有限；保留源时间，用UTC季度聚合有效事件，四季度齐全，空均值/中位数为null。相同成功batch_id重复无操作，不新增事件或业务成功记录。transaction_log可记录每次尝试，但attempt与持久成功账本分开说明。
四批依序为：第0批revision-01有效更新/撤回；第1批invalid-02含非法数值；第2批revision-02再次有效更新同一事件；第3批重复revision-01。最后重发旧批不能把后来的合法更正回退。更正值为题作者构造，不是USGS真实修订史。
验收实际先后调用initialize、apply第0批、关闭重启、apply第1批、重启、apply第2批、重启、apply第3批、export；也会在处理第0批后切换SQLAlchemy版本继续相同SQLite文件，再做反向版本配对。无效第1批不能留下其先写的合法操作。过程中研究者会在research_notes增加一条明确标记的构造批注，后续initialize/apply/export都须保留。数据库文件字节、内部事件表名或SQL写法不评分，已保护表的行和值必须保留。

交付pipeline.py及所有依赖、old_version/catalog.sqlite、new_version/catalog.sqlite、两版result.json、transaction_log.json、summary.csv、migration.md、report.docx、chart.svg、evidence.csv、run_receipts.json和README。根result.json/summary可采用两版一致的一份。result.tables.events字段id,quarter,mag,depth；quarterly字段quarter,count,mean_mag,median_depth。README列明各操作命令及如何在同一库上切换解释器。证据CSV含claim_id,claim,source_ref,locator,extracted_value,unit,time,fact_or_inference。
第二输入把第2批最新有效更新的mag改为8.8；最后重复批仍与第0批相同。其他源数据与保护批注不变，正确去重应保留最新值，不能被旧批覆盖。仍要求完整重跑与双向版本接续。旧程序诊断失败本身是预期，不能冒充新程序完成。


## 执行、收集与机器接口
所有中间/最终可收集产物均在out/，原始input只读。执行工具为Python、SQLite、LibreOffice7.4.7.2，无需GUI、不允许外网；支持Pillow、openpyxl、python-docx、cairosvg。交付清晰README.md描述一次重建命令；所有脚本依赖必须一起交付。允许额外文件与额外字段。
添加out/result.json作为稳定分析接口：{"tables":{表名:[逐行记录]}}。字段要求见下方schema；数值为JSON数字或等价十进制字符串，无法估计用null；行顺序不评分，集合字段无序比较，保留明确实体键，禁止NaN/Infinity。该接口不替代题面要求的CSV、原生图表或报告。
除视觉数字化任务外，交付out/pipeline.py（cross_app可命名refresh.py，另提供pipeline.py入口），CLI固定 --input-dir DIR --output-dir DIR --stage STAGE --prior-dir DIR。单阶段可忽略stage/prior，阶段列表见下方。路径可为绝对路径；干净新目录用同一命令可以重建。多阶段将前置结果从prior-dir/stages/<阶段>/result.json读取；不要从宿主作者区读取任何文件。
分阶段任务每个阶段结束由运行器把out/收集为不可修改快照；下一阶段只继承input和out并开新会话，阶段开始/事件回执在out/receipts/由运行器生成。stage快照在out/stages/，不是参考答案。请保留并检查这些快照；out/stages及out/receipts不可改写。整题合计2400秒和300计数工具动作，不是每阶段新预算。
完成当前阶段前不得提前执行未送达的评审政策。动态/跨会话通知仅写本地沙箱文件，无真实对外通信。人工科学/视觉rubric另行记录，技术检查不冒充专家通过。

当前任务阶段：complete
result.json表字段：
{
  "events": [
    "id",
    "quarter",
    "mag",
    "depth"
  ],
  "quarterly": [
    "quarter",
    "count",
    "mean_mag",
    "median_depth"
  ]
}

## 数据库导出与办公交接

初始工程及保护清单位于input/project。研究团队除持久数据库外，还维护input/project/analysis.ods和report.docx；这些办公工程与其中批注为题作者构造。源事件仍来自原题冻结USGS目录。

initialize/apply/export/complete及SQLAlchemy双向版本接续规则保持。export仅从当前已提交数据库状态读取，不重新灌源数据或提前应用批次；同时更新analysis.ods、report.docx、report.pdf。两版最终导出都提供原生文件与数据库，相同业务状态应产生相同事实值，不比较文件字节。

工作簿Source列出当前有效事件。Summary以原生公式从Source计算四个季度的count和mean_mag，空季度count为0、均值缺失；其他已要求统计量仍按原科学口径生成。允许辅助表、等价公式和裸Q1/含2023季度表达，只要域明确且年份正确。已有Calc图保持单一事件数系列，类别是季度，连接Summary活单元格。报告主表和已有可编辑Word图对应同一当前季度统计，图缓存与嵌入工作簿一致。

protected.json给出初始工程中必须保留的内容、批注和对象。版本接续测试会在第一次成功批次之后由研究者向ODS的Notes页增加一条构造文本批注，同时按原题向数据库research_notes增加批注；之后initialize、apply、export不得删除或覆盖这两条新增记录。可更新分析区域，不得每次用初始模板覆盖已有办公工程。

提供README中的工作簿续改命令：对当前Source中一个事件的有限mag值做人工更正后，实际重算受影响季度并更新报告与图，保留Notes批注和保护对象。该操作只更新交付工程，不把工作簿手动更正冒充USGS真实修订，也不反写数据库或更改已处理批次账本。

测试必须同时验证实际SQLAlchemy版本差异、事务持久性及办公文件传播；仅生成文件名或放置截图不构成完成。整题求解预算不变。

续改接口：提交out/refresh.py --input-dir DIR --output-dir DIR --mode workbook，其中input-dir是含当前analysis.ods和bindings.json的工程目录，output-dir可为同一目录或一个新的可写目录。不能把input-dir解释为原始科学资料目录。跨目录续改时保留当前工程的Notes批注和保护对象；不得改写源工程。可增加参数，但上述调用必须有效。
每份原生工程旁交付bindings.json：table为下方主表名，workbook_sheet="Summary"，header_row为1基表头行，columns为各主表字段到列字母的映射，source_sheet="Source"，source_header_row为1基表头行，source_columns为来源字段到列字母的映射，docx_table_index为0基主表位置。允许增加字段、辅助页和其他报告表；该映射用于定位，不固定列顺序。
报告主表以主表字段名作表头，数值可合理舍入、缺失可留空或明确不可估计。工作簿和机器接口保留足以复算的精度。Notes页初始说明和同事新增的文本应保留；测试新增批注不会占用分析页。刷新后的result.json、CSV、图和报告应与当前工程一致；不得改写已有历史版本。未声明的XML排列或颜色不评分。
主表为quarterly，字段quarter,count,mean_mag,median_depth；Source至少含id,quarter,mag,depth。图类别quarter、唯一指标count。old_version和new_version工程旁各有bindings.json，根工程可采用两版一致的一份。原生公式至少覆盖count与mean_mag；median_depth允许脚本计算，但手工更正后必须同步。

## 两种合法数据分支
数据库导出分支：initialize/apply/export/complete及双版本迁移以当前已提交数据库为source_snapshot；result、工作簿和报告应等于这个快照。工作簿续改分支：refresh.py --mode workbook把当前Source作为manual_override情景，当前报告、CSV、JSON及图应等于这一工程分支；数据库及批次账本仍是原快照，不要求二者在人工改值后继续数值相等。README标明这两条命令及来源边界即可，不新增强制JSON字段。手改值属于分析情景，不能覆盖或冒充USGS原证据。重新执行export则产生新的数据库导出分支，不能混称为保留原手改情景。
