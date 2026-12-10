# 私有参考与真实成果继承
baseline/draft与baseline/revision直接复制旧P04唯一有效Sol实际交付，来源见provenance/source_record.json。它们不是新增委托的答案，也不是Agent初始输入。reference.py以这些正确原生成果为底座，保留原有事实、公式、超链接、正文及表格，增加SR/SF/SD接口、阶段费用、闭合行动和实际初稿对照。

离线生成：先 `python reference.py --phase draft --out DEST/draft`，再 `python reference.py --phase revision --out DEST/revision --draft DEST/draft`。本轮只以作者系统Python运行，未执行solve.sh、Harbor、Oracle或容器。输出缓存来自旧正确缓存及离线明确算术，绝不标作Office重算完成。

阶段solution/solve.sh是未来Oracle挂载入口；不是绕过运行准入的运行器。两阶段各自私有副本供Harbor标准分阶段挂载，必须与根reference.py保持一致。新候选的Office重开、重算、视觉与参考生命周期仍pending。
