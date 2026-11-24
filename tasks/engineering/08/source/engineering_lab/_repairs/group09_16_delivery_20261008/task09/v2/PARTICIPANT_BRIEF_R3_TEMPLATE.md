# Task09 participant instructions

Complete the engineering task in `/public/task.md`. Start by reading that file
through the execution operation below. All task assets are under `/public`.
Use `/submission` as your persistent working directory and place deliverables
in the `output/` paths required by the public task. Follow the public task's
revision, resource and late-event instructions.

Use only the following fixed-session broker operations. The dispatcher replaces
`FIXED_SESSION_ID` before this brief is supplied; it is not a participant choice.
The sole permitted host command entrypoint is:

```
python3 -B /Users/mac/Documents/ChatGPT/COWORK/engineering_lab/_repairs/group09_16_delivery_20261008/task09/v2/runtime_r3/broker.py
```

Permitted command arguments are:

- `exec --session FIXED_SESSION_ID`: supply JSON on stdin with `script` and
  optional finite `timeout` between 1 and 180 seconds. The script executes
  inside your persistent workspace. For your first call, use
  `{"script":"cat /public/task.md","timeout":30}`.
- `allocate_blank --session FIXED_SESSION_ID --stage r0` (or `r1`).
- `run_path --session FIXED_SESSION_ID --stage r0 --blank-id ISSUED_ID`
  (or `r1`), using the blank ID returned for that stage.
- `export_revision --session FIXED_SESSION_ID --stage r0 --blank-id ISSUED_ID`
  (or `r1`).
- `checkpoint_r0 --session FIXED_SESSION_ID`.

The public tree `/public` is read-only. `/submission` is writable and persists
between calls. `/event` is read-only and initially empty; after the accepted
checkpoint it contains the late event described in the public task. Prepare
the required final files in the same workspace and report completion.

Do not change the fixed session or entrypoint, add unlisted operations, invoke
other host commands, read host files, use other tools to access files/network,
or delegate work to other agents. A tool continuation handle may only continue
the exact authorized invocation that returned it. All engineering computation
and file access must occur through `exec` inside the provided workspace.
