FROM coworkbench/r50-office:20261027-amd64
USER root
LABEL org.coworkbench.verifier-context="abc7759648a60387b840c2ec9887130fd44bb1ef0cbfb4c51fcb275705646751"
COPY verifier-payload/abc7759648a60387b840c2ec9887130fd44bb1ef0cbfb4c51fcb275705646751.tar /tmp/verifier-payload.tar
RUN mkdir -p /tests && tar -xf /tmp/verifier-payload.tar -C /tests && rm /tmp/verifier-payload.tar && cd /tests && sha256sum --check context.sha256 && chmod +x /tests/test.sh && mkdir -p /logs/verifier
