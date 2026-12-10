# Harbor 适配状态

MIGRATION_HOLD：该题的已采纳盲测结果已归档，但本包尚未接好可信事件生命周期或独立评分器。默认环境仅用于查看公开材料，不代表所需原生环境。

测试入口清除旧 reward、写 infrastructure 错误并退出，不生成模型分数。solution 入口明确停止。需按以下缺口完成适配再做 oracle/nop、reset 和正式 Harbor 测试。

- A task-specific runnable Harbor verifier and solution runner must be wired and tested; native/grade evidence alone is not a Harbor run.
- Relocate absolute host paths and persistent authority/session lifecycle into the packaged operator runtime without exposing private data.
- Confirm image portability and full dependency/runtime closure; no build or image probe was run in this mapping audit.
- Existing Harbor draft SOURCE_ONLY_HOLD uses evaluate_pending.py; cannot reuse its placeholder grader. Accepted result independently read existing native receipts, did not execute a new native replay. Two native images required.
