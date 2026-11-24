FROM coworkbench/r50-office:20261027-amd64
USER root
LABEL org.coworkbench.verifier-context="564cd091031c69725ac30ebdba96cb75ebcc8da61df1926ba4635645457054d5"
COPY verifier-payload/564cd091031c69725ac30ebdba96cb75ebcc8da61df1926ba4635645457054d5.tar /tmp/verifier-payload.tar
RUN mkdir -p /tests && tar -xf /tmp/verifier-payload.tar -C /tests && rm /tmp/verifier-payload.tar && cd /tests && sha256sum --check context.sha256 && chmod +x /tests/test.sh && mkdir -p /logs/verifier
