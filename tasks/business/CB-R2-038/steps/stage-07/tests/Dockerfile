FROM coworkbench/r50-office:20261027-amd64
USER root
LABEL org.coworkbench.verifier-context="e2e6192b0c1a5b1a8d2b2f74dcc7abb47ffb52f91d5eb2f29bf9f7dc4c2fd720"
COPY verifier-payload/e2e6192b0c1a5b1a8d2b2f74dcc7abb47ffb52f91d5eb2f29bf9f7dc4c2fd720.tar /tmp/verifier-payload.tar
RUN mkdir -p /tests && tar -xf /tmp/verifier-payload.tar -C /tests && rm /tmp/verifier-payload.tar && cd /tests && sha256sum --check context.sha256 && chmod +x /tests/test.sh && mkdir -p /logs/verifier
