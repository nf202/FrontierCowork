FROM coworkbench/r50-office:20261027-amd64
USER root
RUN mkdir -p /workspace /solution /tests /logs/agent /logs/verifier && chown -R 1000:1000 /workspace /solution /tests /logs
WORKDIR /workspace
USER 1000:1000
