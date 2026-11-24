FROM coworkbench/r50-office:20261027-amd64
USER root
LABEL org.coworkbench.verifier-context="79783c15cd0673bf8bd03b9826834af5fac54d424112209d19a5cdbbfa3e73c8"
COPY verifier-payload/79783c15cd0673bf8bd03b9826834af5fac54d424112209d19a5cdbbfa3e73c8.tar /tmp/verifier-payload.tar
RUN mkdir -p /tests && tar -xf /tmp/verifier-payload.tar -C /tests && rm /tmp/verifier-payload.tar && cd /tests && sha256sum --check context.sha256 && chmod +x /tests/test.sh && mkdir -p /logs/verifier
