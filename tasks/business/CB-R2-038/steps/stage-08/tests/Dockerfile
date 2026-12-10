FROM coworkbench/r50-office:20261027-amd64
USER root
LABEL org.coworkbench.verifier-context="e82b3291ccce23045ffd30630557576bc7901e0aa1573b34b715421cbd7108e8"
COPY verifier-payload/e82b3291ccce23045ffd30630557576bc7901e0aa1573b34b715421cbd7108e8.tar /tmp/verifier-payload.tar
RUN mkdir -p /tests && tar -xf /tmp/verifier-payload.tar -C /tests && rm /tmp/verifier-payload.tar && cd /tests && sha256sum --check context.sha256 && chmod +x /tests/test.sh && mkdir -p /logs/verifier
