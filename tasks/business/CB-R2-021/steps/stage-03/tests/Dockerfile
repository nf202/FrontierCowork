FROM coworkbench/r50-office:20261027-amd64
USER root
LABEL org.coworkbench.verifier-context="6d16e90071c8d03bf120d69a323b2ab829047b0c23cd3e36b9810dcdd8f96421"
COPY verifier-payload/6d16e90071c8d03bf120d69a323b2ab829047b0c23cd3e36b9810dcdd8f96421.tar /tmp/verifier-payload.tar
RUN mkdir -p /tests && tar -xf /tmp/verifier-payload.tar -C /tests && rm /tmp/verifier-payload.tar && cd /tests && sha256sum --check context.sha256 && chmod +x /tests/test.sh && mkdir -p /logs/verifier
