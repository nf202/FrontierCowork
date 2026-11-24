FROM coworkbench/r50-office:20261027-amd64
USER root
LABEL org.coworkbench.verifier-context="59057748af7ba22e300ca699a69a58c4a9f68e5300ca7be42b4b665c830f563c"
COPY verifier-payload/59057748af7ba22e300ca699a69a58c4a9f68e5300ca7be42b4b665c830f563c.tar /tmp/verifier-payload.tar
RUN mkdir -p /tests && tar -xf /tmp/verifier-payload.tar -C /tests && rm /tmp/verifier-payload.tar && cd /tests && sha256sum --check context.sha256 && chmod +x /tests/test.sh && mkdir -p /logs/verifier
