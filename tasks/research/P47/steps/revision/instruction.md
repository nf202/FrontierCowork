# P47 主题边界更改后的技术趋势研究
你是研发情报研究助理。按/work/input/commission.md、policy.json与output_contract.md完成电池回收标题证据研究，输出台账、趋势图册及独立调研简报。材料仅有OpenAlex固定元数据；委托为构造，不下载全文或联网。

这是draft→revision两阶段任务。先提交业务可识别初稿；控制器归档实际初稿后，下一阶段才投递负责人通知和政策。允许初稿存在业务错误，送达不要求参考级正确。只按当前收到的要求行动，不预测后续。临时文件放/work/scratch，成果放/work/out；/work/input、/work/collected、/work/inbox由控制器管理。勿自填可信回执。

评分范围公开在input/business_rubric.json。technical_diagnostic只作技术诊断，strict_pass保持null等待独立业务裁决。公平接受科学合理替代解释与等价版式。

整题统一执行预算：累计最多5400秒Agent实际执行时间、600次不同的工具执行动作，包含全部阶段，不按阶段重置。工具动作以实际工具执行项计数，包括命令、文件修改、图像查看及其他工具调用；同一动作的开始和完成只算一次。第600次动作允许完成，观察到第601次动作才判动作预算耗尽。镜像构建、宿主排队、环境准备和收集时间不计Agent执行预算。请在预算内完成研究及交付；实际耗尽属于有效未完成，缺失或损坏计数遥测属于运行无效。

当前是revision：先读/work/inbox/revision.json和/work/input/update/policy.json。按实际新政策重做分析，比较/work/collected/draft真实初稿，保留归档字节。同步修订台账、图册和独立brief.docx，解释哪些原主张维持、限定或撤回。
