# P23 execution rules

整题统一执行预算：累计最多5400秒Agent实际执行时间、600次不同的工具执行动作，包含全部阶段，不按阶段重置。工具动作以实际工具执行项计数，包括命令、文件修改、图像查看及其他工具调用；同一动作的开始和完成只算一次。第600次动作允许完成，观察到第601次动作才判动作预算耗尽。镜像构建、宿主排队、环境准备和收集时间不计Agent执行预算。请在预算内完成研究及交付；实际耗尽属于有效未完成，缺失或损坏计数遥测属于运行无效。

Use the supplied materials offline. The solver has no general network access; inference is supplied by the trusted runtime. Only the controller may deliver stage material. This P23 task is single-stage and has no future event or agent-authored receipt requirement.
