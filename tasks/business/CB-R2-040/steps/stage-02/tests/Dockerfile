FROM coworkbench/r50-office:20261027-amd64
USER root
LABEL org.coworkbench.verifier-context="c5c2f303f14b0335aab1a80dc396a7e2cced8ba41c2435e389e8b3222ebdd80c"
COPY verifier-payload/c5c2f303f14b0335aab1a80dc396a7e2cced8ba41c2435e389e8b3222ebdd80c.tar /tmp/verifier-payload.tar
RUN mkdir -p /tests && tar -xf /tmp/verifier-payload.tar -C /tests && rm /tmp/verifier-payload.tar && cd /tests && sha256sum --check context.sha256 && chmod +x /tests/test.sh && mkdir -p /logs/verifier
