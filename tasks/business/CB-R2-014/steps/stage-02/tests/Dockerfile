FROM coworkbench/r50-office:20261027-amd64
USER root
LABEL org.coworkbench.verifier-context="b726ef69f7da8b04ab03ea90db24fce97eda2d528d26fa0014e55e24e8f5966b"
COPY verifier-payload/b726ef69f7da8b04ab03ea90db24fce97eda2d528d26fa0014e55e24e8f5966b.tar /tmp/verifier-payload.tar
RUN mkdir -p /tests && tar -xf /tmp/verifier-payload.tar -C /tests && rm /tmp/verifier-payload.tar && cd /tests && sha256sum --check context.sha256 && chmod +x /tests/test.sh && mkdir -p /logs/verifier
