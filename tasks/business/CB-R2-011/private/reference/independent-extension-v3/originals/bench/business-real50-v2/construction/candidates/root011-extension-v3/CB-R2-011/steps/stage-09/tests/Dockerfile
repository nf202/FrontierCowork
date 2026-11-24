FROM coworkbench/r50-office:20261027-amd64
USER root
LABEL org.coworkbench.verifier-context="9e21e0d5c235dc646dec1d55a6e5fcbdbf3f1501ae238b664f7d0b7a288ffd63"
COPY verifier-payload/9e21e0d5c235dc646dec1d55a6e5fcbdbf3f1501ae238b664f7d0b7a288ffd63.tar /tmp/verifier-payload.tar
RUN mkdir -p /tests && tar -xf /tmp/verifier-payload.tar -C /tests && rm /tmp/verifier-payload.tar && cd /tests && sha256sum --check context.sha256 && chmod +x /tests/test.sh && mkdir -p /logs/verifier
