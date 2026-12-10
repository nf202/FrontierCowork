FROM coworkbench/r50-office:20261027-amd64
USER root
LABEL org.coworkbench.verifier-context="eb74d31f83ad8e7cd5020728e2b527091f745898acdebab22e9c6f266aa260e8"
COPY verifier-payload/eb74d31f83ad8e7cd5020728e2b527091f745898acdebab22e9c6f266aa260e8.tar /tmp/verifier-payload.tar
RUN mkdir -p /tests && tar -xf /tmp/verifier-payload.tar -C /tests && rm /tmp/verifier-payload.tar && cd /tests && sha256sum --check context.sha256 && chmod +x /tests/test.sh && mkdir -p /logs/verifier
