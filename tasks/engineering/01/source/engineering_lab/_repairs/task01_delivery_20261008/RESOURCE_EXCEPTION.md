# Task01 resource policy exception

On 2026-10-08 the root coordinator explicitly authorized task01 to resume at
4.0 GB free disk after the remaining native work was bounded below 250 MB.
The runtime-slot coordinator relayed that instruction to the manager and builder.
This supersedes the initial 5 GB floor for task01 only; it does not authorize
image pulls, broad copies, unrelated cleanup or changes to other running tasks.

New task01 jobs require at least 4,000,000,000 free bytes. The existing paused
owned qualification container may resume. Existing task01 execution is paused
only below 2 GB or on confirmed unbounded growth under that instruction.
Every native compute stage remains limited to one CPU and one GiB memory.

The initial qualification pause and any subsequent timeout remain in retained
evidence. Production-code changes are versioned and reviewed; a resource-policy
exception does not establish native feasibility or model success.
