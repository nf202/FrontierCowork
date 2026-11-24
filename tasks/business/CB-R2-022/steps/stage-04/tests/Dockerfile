FROM coworkbench/r50-office:20261027-amd64
USER root
LABEL org.coworkbench.verifier-context="3a593ecab49fbe33c16c40048463abb1fc615ed527e67f1f032f5de24631fc7a"
COPY verifier-payload/3a593ecab49fbe33c16c40048463abb1fc615ed527e67f1f032f5de24631fc7a.tar /tmp/verifier-payload.tar
RUN mkdir -p /tests && tar -xf /tmp/verifier-payload.tar -C /tests && rm /tmp/verifier-payload.tar && cd /tests && sha256sum --check context.sha256 && chmod +x /tests/test.sh && mkdir -p /logs/verifier
