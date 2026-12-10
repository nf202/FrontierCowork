FROM coworkbench/r50-office:20261027-amd64
USER root
LABEL org.coworkbench.verifier-context="0c04ca65d764174866d6063f0fc3bae1e75f1b843212b70cbb2370a6d56a5f94"
COPY verifier-payload/0c04ca65d764174866d6063f0fc3bae1e75f1b843212b70cbb2370a6d56a5f94.tar /tmp/verifier-payload.tar
RUN mkdir -p /tests && tar -xf /tmp/verifier-payload.tar -C /tests && rm /tmp/verifier-payload.tar && cd /tests && sha256sum --check context.sha256 && chmod +x /tests/test.sh && mkdir -p /logs/verifier
