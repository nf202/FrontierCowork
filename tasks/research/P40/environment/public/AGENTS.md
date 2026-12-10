P40 public execution rules

Unified whole-task execution budget: a cumulative maximum of 5400 seconds of actual Agent execution time and 600 distinct tool execution actions, covering all stages, not reset per stage. Tool actions are counted by actual tool execution items, including commands, file modifications, image viewing, and other tool calls; the start and completion of the same action count only once. The 600th action is allowed to complete; the action budget is judged exhausted only when a 601st action is observed. Image building, host queuing, environment preparation, and collection time do not count toward the Agent execution budget. Complete the research and deliverables within the budget; actual exhaustion is a valid incompletion, while missing or corrupted count telemetry makes the run invalid.

Work from /work/input and deliver to /work/out. Network is unavailable except the configured inference transport. This task has one stage; no hidden future delivery is required.
