FROM coworkbench/r50-office:20261027-amd64
USER root
LABEL org.coworkbench.verifier-context="16b5d7855d07b183133a332f80163887b2340da4cdab2d9a8843c269cf0c5b17"
COPY verifier-payload/16b5d7855d07b183133a332f80163887b2340da4cdab2d9a8843c269cf0c5b17.tar /tmp/verifier-payload.tar
RUN mkdir -p /tests && tar -xf /tmp/verifier-payload.tar -C /tests && rm /tmp/verifier-payload.tar && cd /tests && sha256sum --check context.sha256 && chmod +x /tests/test.sh && mkdir -p /logs/verifier
