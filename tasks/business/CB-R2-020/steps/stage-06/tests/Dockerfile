FROM coworkbench/r50-office:20261027-amd64
USER root
LABEL org.coworkbench.verifier-context="0e253604aa46c6ffb0c67fdb31e5e36428c96a42371e56840a66ec5b672812ae"
COPY verifier-payload/0e253604aa46c6ffb0c67fdb31e5e36428c96a42371e56840a66ec5b672812ae.tar /tmp/verifier-payload.tar
RUN mkdir -p /tests && tar -xf /tmp/verifier-payload.tar -C /tests && rm /tmp/verifier-payload.tar && cd /tests && sha256sum --check context.sha256 && chmod +x /tests/test.sh && mkdir -p /logs/verifier
