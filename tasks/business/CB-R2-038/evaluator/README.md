# Evaluation mapping

Harbor task.toml selects each steps/stage-XX/tests/test.sh in its separate verifier image. Native state snapshots and delivered artifacts are evaluated; /logs/verifier/evaluation.json records individual checks and reward.txt records the stage result. Stage rewards aggregate by mean. Independent references, equivalent/incorrect-output controls and inheritance boundaries are documented in review.md and reset_report.json.
