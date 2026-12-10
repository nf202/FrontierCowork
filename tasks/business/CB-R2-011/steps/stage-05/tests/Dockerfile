FROM coworkbench/r50-office:20261027-amd64
USER root
LABEL org.coworkbench.verifier-context="ccf46bf55559828020abca443e63405bd29293b1bbdf43c7cc2026b7a77eb008"
COPY verifier-payload/ccf46bf55559828020abca443e63405bd29293b1bbdf43c7cc2026b7a77eb008.tar /tmp/verifier-payload.tar
RUN mkdir -p /tests && tar -xf /tmp/verifier-payload.tar -C /tests && rm /tmp/verifier-payload.tar && cd /tests && sha256sum --check context.sha256 && chmod +x /tests/test.sh && mkdir -p /logs/verifier
