# P04 stage_protocol_revision_v1

完整任务候选；唯一活动阶段协议为 business_stage，见 execution_contract.json。task.toml 不含评分转段门。根题面已逐阶段完整嵌入，宿主需核验实际送达字节。

旧 setup/controller 文件仅为 fail-closed deprecated 哨兵，不能执行或作为回退；旧实现按基线 89074f42173a7978ba06e63d9fb1d5d7f17d10dcd0dbf835d6fad7173f389010 的 inherited_evidence.json 索引读取。宿主先归档真实产物和执行证据，再投递、独立回读，最终与 Harbor 实收双核。没有本轮真实运行证据。

构建 context 只可 environment；COPY 仅 public。私有 task、solution、tests/gold、provenance、events、未来题面/payload 不得进入Solver镜像或挂载；基镜像历史层及实际挂载仍需现场证明。Oracle只获当前 steps/<stage>/solution 的精确允许文件，初稿代码已按阶段裁枝；不得上传整个 solution 树。独立verifier在收集后隔离运行，不向作答者暴露答案。

源资产、科学规则、容差、0–3锚点/各轴>=2/实质否决、合法替代及reference原生成果继承。只修阶段可见性及P06真实draft路径；不以新hash授采样、retry、strict或发布资格。P09基线内容独审仍pending；四题协议/运行联合独审均pending。

## r2 标准 Harbor 适配（2026-11-19，待原生验证与用户决定）

标准 Harbor 没有 business_stage 主机钩子。本副本把作者的 exit 78 弃用桩换成 `steps/*/workdir/setup.sh` 非 root 适配：Harbor 以 root 上传 workdir 安装新材料（0444），setup 以 research 身份核验哈希、做机械可读性门槛、把实际初稿复制为只读历史并写明“非受保护”的回执 /work/collected/receipt.json。这偏离 execution_contract.json 的“no local fallback”，仅在主机钩子缺位时使用；详见 protocol/r2_standard_harbor_adapter.json。
