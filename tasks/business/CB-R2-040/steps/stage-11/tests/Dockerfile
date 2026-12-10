FROM coworkbench/r50-office:20261027-amd64
USER root
LABEL org.coworkbench.verifier-context="76e7097c2c11a77ef979786899dc89b3e5f0091d8f2a09e8f64741727a364289"
COPY verifier-payload/76e7097c2c11a77ef979786899dc89b3e5f0091d8f2a09e8f64741727a364289.tar /tmp/verifier-payload.tar
RUN mkdir -p /tests && tar -xf /tmp/verifier-payload.tar -C /tests && rm /tmp/verifier-payload.tar && cd /tests && sha256sum --check context.sha256 && chmod +x /tests/test.sh && mkdir -p /logs/verifier
