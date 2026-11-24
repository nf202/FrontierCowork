FROM coworkbench/r50-office:20261027-amd64
USER root
LABEL org.coworkbench.verifier-context="f969d9df6739663cba5fef2c28b9734a09e595f5f4a681ed419ff1a2c35554e6"
COPY verifier-payload/f969d9df6739663cba5fef2c28b9734a09e595f5f4a681ed419ff1a2c35554e6.tar /tmp/verifier-payload.tar
RUN mkdir -p /tests && tar -xf /tmp/verifier-payload.tar -C /tests && rm /tmp/verifier-payload.tar && cd /tests && sha256sum --check context.sha256 && chmod +x /tests/test.sh && mkdir -p /logs/verifier
