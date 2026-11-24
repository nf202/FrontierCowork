FROM coworkbench/r50-office:20261027-amd64
USER root
LABEL org.coworkbench.verifier-context="5255c0d46329ddfd25f76dcb39f0fd09898eba9e2ba464cdbf171ccaf5a8e625"
COPY verifier-payload/5255c0d46329ddfd25f76dcb39f0fd09898eba9e2ba464cdbf171ccaf5a8e625.tar /tmp/verifier-payload.tar
RUN mkdir -p /tests && tar -xf /tmp/verifier-payload.tar -C /tests && rm /tmp/verifier-payload.tar && cd /tests && sha256sum --check context.sha256 && chmod +x /tests/test.sh && mkdir -p /logs/verifier
