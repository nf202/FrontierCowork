FROM coworkbench/r50-office:20261027-amd64
USER root
LABEL org.coworkbench.verifier-context="ddc1d1e2fa119eaac8424c70c526cd54d98cde73b6729dace470bda782a831f1"
COPY verifier-payload/ddc1d1e2fa119eaac8424c70c526cd54d98cde73b6729dace470bda782a831f1.tar /tmp/verifier-payload.tar
RUN mkdir -p /tests && tar -xf /tmp/verifier-payload.tar -C /tests && rm /tmp/verifier-payload.tar && cd /tests && sha256sum --check context.sha256 && chmod +x /tests/test.sh && mkdir -p /logs/verifier
