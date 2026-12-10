FROM coworkbench/r50-office:20261027-amd64
USER root
LABEL org.coworkbench.verifier-context="e75e5482c545f2af8b58e5f851f644d6ebb0f8031b4f6d3ce76d0d13aedad6a7"
COPY verifier-payload/e75e5482c545f2af8b58e5f851f644d6ebb0f8031b4f6d3ce76d0d13aedad6a7.tar /tmp/verifier-payload.tar
RUN mkdir -p /tests && tar -xf /tmp/verifier-payload.tar -C /tests && rm /tmp/verifier-payload.tar && cd /tests && sha256sum --check context.sha256 && chmod +x /tests/test.sh && mkdir -p /logs/verifier
