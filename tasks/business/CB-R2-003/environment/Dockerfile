FROM coworkbench/r50-office:20261027-amd64
USER root
COPY --chown=1000:1000 input/ /workspace/input/
COPY --chown=1000:1000 instruction.md /workspace/instruction.md
RUN mkdir -p /workspace/output && chown -R 1000:1000 /workspace
WORKDIR /workspace
USER 1000:1000
