FROM coworkbench/r50-office:20261027-amd64
USER root
LABEL org.coworkbench.verifier-context="accbbb3395f36ad4b60838a76ed2141fbdc3fabaff4f8a7bfe6fa20689830110"
COPY verifier-payload/accbbb3395f36ad4b60838a76ed2141fbdc3fabaff4f8a7bfe6fa20689830110.tar /tmp/verifier-payload.tar
RUN mkdir -p /tests && tar -xf /tmp/verifier-payload.tar -C /tests && rm /tmp/verifier-payload.tar && cd /tests && sha256sum --check context.sha256 && chmod +x /tests/test.sh && mkdir -p /logs/verifier
