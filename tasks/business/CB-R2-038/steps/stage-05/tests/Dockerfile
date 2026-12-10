FROM coworkbench/r50-office:20261027-amd64
USER root
LABEL org.coworkbench.verifier-context="3c98d7997591e09085305133083b23218f26560fe2f029934405dd8eaf36e9d7"
COPY verifier-payload/3c98d7997591e09085305133083b23218f26560fe2f029934405dd8eaf36e9d7.tar /tmp/verifier-payload.tar
RUN mkdir -p /tests && tar -xf /tmp/verifier-payload.tar -C /tests && rm /tmp/verifier-payload.tar && cd /tests && sha256sum --check context.sha256 && chmod +x /tests/test.sh && mkdir -p /logs/verifier
