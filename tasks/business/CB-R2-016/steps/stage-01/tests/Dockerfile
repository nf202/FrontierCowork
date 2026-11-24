FROM coworkbench/r50-office:20261027-amd64
USER root
LABEL org.coworkbench.verifier-context="6109d69dba1afdf0f5c02b1c20446e525891b8ee2a618ecc712c311e0155e2cd"
COPY verifier-payload/6109d69dba1afdf0f5c02b1c20446e525891b8ee2a618ecc712c311e0155e2cd.tar /tmp/verifier-payload.tar
RUN mkdir -p /tests && tar -xf /tmp/verifier-payload.tar -C /tests && rm /tmp/verifier-payload.tar && cd /tests && sha256sum --check context.sha256 && chmod +x /tests/test.sh && mkdir -p /logs/verifier
