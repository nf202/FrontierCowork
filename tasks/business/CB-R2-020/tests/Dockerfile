FROM coworkbench/r50-office:20261027-amd64
USER root
LABEL org.coworkbench.verifier-context="66aa1daf22639bf8e3e4034a3a44162467d4ad880606c29ed97b8a0173e1466b"
COPY verifier-payload/66aa1daf22639bf8e3e4034a3a44162467d4ad880606c29ed97b8a0173e1466b.tar /tmp/verifier-payload.tar
RUN mkdir -p /tests && tar -xf /tmp/verifier-payload.tar -C /tests && rm /tmp/verifier-payload.tar && cd /tests && sha256sum --check context.sha256 && chmod +x /tests/test.sh && mkdir -p /logs/verifier
