FROM coworkbench/r50-office:20261027-amd64
USER root
LABEL org.coworkbench.verifier-context="4e187d78da5f6b5f6c2965d7112cf2090781314d68f11721574cdc09528418b0"
COPY verifier-payload/4e187d78da5f6b5f6c2965d7112cf2090781314d68f11721574cdc09528418b0.tar /tmp/verifier-payload.tar
RUN mkdir -p /tests && tar -xf /tmp/verifier-payload.tar -C /tests && rm /tmp/verifier-payload.tar && cd /tests && sha256sum --check context.sha256 && chmod +x /tests/test.sh && mkdir -p /logs/verifier
