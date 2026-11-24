# Task25 — inspection rendezvous commission R3

## 1. 数据来源与需求真实性

原 source31 的轨道、推进器、制造/基准和热约束素材均是原作者合成基准，不是航天器实测飞行数据。任务锚定 GN&C 检查交会、制造夹具与晚到安全限制，但不冒充真实航天飞行工单。新使命初态/目标星历是本次授权 commissioning 的自洽合成数据，原始不自洽素材继续保留作来源/异常证据。

## 2. 构造与验证

用户明确允许以新修订重建，任何旧成绩不继承。原件在255s评估追踪器却使用180s目标，且初始两对象重合违反24m keepout。R3统一两体时钟到255s，保留原5km/0.01km/s外门槛、0.42N/0.28 duty/1850s Isp/127.4kg推进参数。非零初态由物理包络内可行推进方案逆积分构造，独立DOP853正向复验；不是任意放宽旧阈值。

新增检查任务需要40m inspection stand-off。实际晚到半径32m时，8m安全余量对半分配：4m位姿误差及4/60m/s一阶漂移门槛；此外必须真实两体积分60s零推力保持且始终在32m外。公开契约给一般公式(40-R)/2及其60s速度预算，实际晚到事件字节只由operator在90s真实checkpoint后发布。完整推导见公开COMMISSION_R3.md，实际版本数值及私有构造证明留在operator/本README，不预塞进candidate公开树。

原生FreeCAD复核实际参数化图、双基准、三个真实8mm/42mm pitch通孔、六条3mm圆角、64×12mm台阶和24→32m真实圆柱包络。强制全图重算并拒绝与缓存BRep不一致；另导出仅六个最终角色的role_only.step并重新导入，避免把中间工具体当最终制造形状。原source helper的FCStd/STEP拓扑复核也保留。保护几何使用完整BRep/Placement签名作为快速身份判定，签名不同则实际比较世界坐标实体的对称差体积和边界坐标，允许容差内等价参数化，不能仅凭粗bbox/volume或哈希不同判零。最终从同trial私有90s全13状态重新积分后缀，并独立全重放两版轨道及CAD。

## 3. 难度与模型结果

Luna/Astra 盲测、整体通过率、实际命令/GUI操作分布及难度：待定。Astra目标不超过70%，未测不填分。作者私有参考知道可行构造，不称盲测；不向solver显示命令次数，不用条数判失败。

## 4. 特征

本题是native CLI/API，不是GUI-only。覆盖轨道/推进/几何单位耦合、可编辑三维原生CAD、真实跨进程状态checkpoint与保护前缀/晚到后缀依赖。旧thermal_duty表保留作来源，不声称已有经验证的温度/热模型，也不以热耦合给本题增加覆盖标签。是否计入官方多模态等维度由全包统一覆盖矩阵裁定，不用原生CAD存在替代GUI操作证据。

## 5. Harbor与软件环境

标准目录包含task.toml、instruction.md、environment、solution、tests。还必须加载总包提供的host-operator provider及reference agent，使用harbor_run.py；不是裸harbor run可自动恢复全部权限边界的任务。candidate只见公开数据，不见operator_host、参考解或私有评估器。主镜像由本题Dockerfile离线构建；独立飞行求解固定191f0d719d2fe1fadb91b9062dc8a21aa62dd8439bb8db4eea0da76454c24549镜像，原生CAD固定bdd9e1fe46a170173362d262cb2472997781243477e845ce73183c8d57b79088镜像。

原生输出根使用受控Linux组权限，不依赖Desktop容错：只对新建空目录由固定镜像最小helper保留host owner、GID65534、mode2770；helper只挂这个输出根，最小CHOWN/FOWNER/FSETID，不挂输入、authority或keys。真实科学worker仍65534:65534、cap-drop ALL、输入只读。Linux tmpfs标准库probe确认worker能写、其他UID不能写、RO输入与authority不能改；完整异机Linux宿主复现仍待独立验收。
合法0600/0700输入只复制到另建的0444文件/0555目录副本，只读挂载；真实candidate、capture和source的字节/权限不变。输入复制拒绝符号链接、hardlink及special并剥除exec/set-ID位；worker的workdir/HOME固定独立/tmp，不能借可写缓存跨进输入或authority。

## 6. 数据与软件权限

新增代码/commissioning数据由本次修复生成，未下载外部素材，不调用付费软件/API。原来源与权利台账、依赖LICENSE/NOTICE继续保留；运行成功不代表已获得公开再分发/发布授权，发行范围仍需总包台账复核。

## 7. 数量、身份与拆分

display25，lineage source31，版本authorized-rendezvous-commission-R3-20261029。它是50题中的一题，新版本单独验收；是否入bench或仅训练，待科学审阅、独立复现和模型难度结果决定。

## 8. 证据与经验

实际Harbor正/负基线及所有开发失败保存在包外repair_extensions/remaining_adapters/checks25*；独立物理可达性与零推力、错误时标、穿keepout、禁推段、错误行、超duty、NaN负例见TASK25_PHYSICAL_REACHABILITY_AND_NEGATIVES.json，不能把文件存在当成当前冻结版已通过。原生Fillet合法使用有界Edges成员；拒绝泛化Python/表达式/外部恢复引用。科学未过、模型失败、产物违反和环境故障必须分别记账。
# Current source revision: commission-r4-original-inputs-runtime-20261102

This is a new original seven-input/six-public-helper revision, not an inherited
historical result. Current physics/threshold/native evaluator/budgets stay R3;
new main/verifier source-to-image binding and fresh NOP/reference are pending.
Historical package notes below do not qualify this new source or grant unknown
old input/runtime rights. Original source and records remain in the old root.

