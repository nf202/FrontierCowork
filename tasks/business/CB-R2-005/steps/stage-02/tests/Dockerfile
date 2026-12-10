FROM coworkbench/r50-office:20261027-amd64
USER root
LABEL org.coworkbench.verifier-context="5238d1d35418d7d73b6f5fd5e0bd3791ddd6f8d9d2765a3cf0562acece47a0f1"
COPY verifier-payload/5238d1d35418d7d73b6f5fd5e0bd3791ddd6f8d9d2765a3cf0562acece47a0f1.tar /tmp/verifier-payload.tar
RUN mkdir -p /tests && tar -xf /tmp/verifier-payload.tar -C /tests && rm /tmp/verifier-payload.tar && cd /tests && sha256sum --check context.sha256 && chmod +x /tests/test.sh && mkdir -p /logs/verifier
