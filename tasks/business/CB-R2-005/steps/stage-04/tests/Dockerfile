FROM coworkbench/r50-office:20261027-amd64
USER root
LABEL org.coworkbench.verifier-context="f5393c9bcc4335153c06ff6151a0e86a64275ba16d8b632962b96c4af795e33d"
COPY verifier-payload/f5393c9bcc4335153c06ff6151a0e86a64275ba16d8b632962b96c4af795e33d.tar /tmp/verifier-payload.tar
RUN mkdir -p /tests && tar -xf /tmp/verifier-payload.tar -C /tests && rm /tmp/verifier-payload.tar && cd /tests && sha256sum --check context.sha256 && chmod +x /tests/test.sh && mkdir -p /logs/verifier
