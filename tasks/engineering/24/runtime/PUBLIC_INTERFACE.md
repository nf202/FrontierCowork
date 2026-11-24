# Public native endpoint

Only a fresh isolated task24 container is exposed. The complete contract is
`/task/instruction.md`; `/task` is baked read-only into the pinned main image.
The working directory and permitted delivery root are `/workspace` and
`/workspace/submission`. Temporary calculation is allowed in `/tmp` and
`/home/engineer`. User60000 has no private or host workspace mounts, no
network, Docker socket or privileged capabilities. The container includes
Python3/Pillow/NumPy, Blender3.4.1, OpenFOAM1912, and FFmpeg5.1.9.

The dispatcher passes the actual session/owner/full CID. Public command API:
`python3 OPERATOR exec --session SESSION --owner OWNER --cid FULL_CID -- COMMAND ARG...`
Commands execute only inside that exact container as UID60000 with cwd
`/workspace`. `/bin/bash -lc 'COMMAND'` is available for ordinary shell work.
No special solver checkpoint or grader endpoint exists. The immutable public
event describes the second engineering revision. End by leaving the required
files in `/workspace/submission` and providing a final reply. The trusted
dispatcher then stops the exact container, seals its retained output, and
invokes separate private artifact grading. Self-reported pass does not count.

The allowed active solve time is3600 seconds, beginning only after healthy
input-ready setup and first task exposure to the fresh model. Native calculation
inside the solve counts. The dispatcher owns that clock; no operation count
limit applies. Private grading is outside the solve clock.

Runtime revision r2 explicitly fixes both main and private-grader memory and
memory-plus-swap to 3 GiB (no additional swap). The original named-volume
workspace design and all public/native scientific inputs remain unchanged.
Private grading records a full grader CID before starting it, has a 600-second
execution deadline, and verifies that exact owned container is stopped before
removing it on completion or timeout. Its lifecycle receipt records reaping;
a supervision failure is infrastructure-null, never a scientific result.
