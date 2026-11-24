FROM coworkbench/r50-office:20261027-amd64
USER root
LABEL org.coworkbench.verifier-context="3be188b689c38fabba5713d9e45cd677f55dba2e6bc7981c25925a63dcdfac21"
COPY verifier-payload/3be188b689c38fabba5713d9e45cd677f55dba2e6bc7981c25925a63dcdfac21.tar /tmp/verifier-payload.tar
RUN mkdir -p /tests && tar -xf /tmp/verifier-payload.tar -C /tests && rm /tmp/verifier-payload.tar && cd /tests && sha256sum --check context.sha256 && chmod +x /tests/test.sh && mkdir -p /logs/verifier
