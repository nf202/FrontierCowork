# Environment prerequisites

This file/API task requires Linux Docker and the supplied LibreOffice/UNO base. No Windows GUI or Microsoft Office licence is required. The solver works with native XLSX files; the isolated verifier uses Python UNO calculateAll. Build the bases before Harbor builds this task:

```sh
docker build -f base-recipes/Dockerfile.office -t coworkbench-v2-office:20261005 base-recipes
docker build -f base-recipes/Dockerfile.office-uno -t coworkbench-v2-office-uno:20261006 base-recipes
```

Run from this environment directory. Build steps need the public Debian/PyPI/npm repositories. Task execution does not: solver network is inference-host allowlisted by the evaluation runner and verifier network is disabled. No provider credential is stored in this package. Node/Codex CLI is installed by the base for the external solver runner; no paid call occurs during image construction.

The shared project base has an independently recorded image/archive digest and package locks for actual calibration. These source recipes permit rebuilding but Debian unpinned packages can change; a new local build is not claimed byte-identical to the calibration image. For distribution use the reviewed archived image digest/package lock, or re-run native reference and controls on a new build. Runtime receipt will identify the tested image; this development package is not yet a released frozen environment.
