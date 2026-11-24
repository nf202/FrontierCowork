FROM coworkbench/r50-office:20261027-amd64
USER root
LABEL org.coworkbench.verifier-context="b2b164ae97b4884926e88568df15f1adc4499c098f9e5734adf4b6dbd4a7fa3b"
COPY verifier-payload/b2b164ae97b4884926e88568df15f1adc4499c098f9e5734adf4b6dbd4a7fa3b.tar /tmp/verifier-payload.tar
RUN mkdir -p /tests && tar -xf /tmp/verifier-payload.tar -C /tests && rm /tmp/verifier-payload.tar && cd /tests && sha256sum --check context.sha256 && chmod +x /tests/test.sh && mkdir -p /logs/verifier
