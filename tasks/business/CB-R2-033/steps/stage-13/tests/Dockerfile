FROM coworkbench/r50-office:20261027-amd64
USER root
LABEL org.coworkbench.verifier-context="11652ea33542ed9f8cd2d51f4c497c826d4ac7c5ca0f8ec068477f9f218ce3f2"
COPY verifier-payload/11652ea33542ed9f8cd2d51f4c497c826d4ac7c5ca0f8ec068477f9f218ce3f2.tar /tmp/verifier-payload.tar
RUN mkdir -p /tests && tar -xf /tmp/verifier-payload.tar -C /tests && rm /tmp/verifier-payload.tar && cd /tests && sha256sum --check context.sha256 && chmod +x /tests/test.sh && mkdir -p /logs/verifier
