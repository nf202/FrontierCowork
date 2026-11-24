FROM coworkbench/r50-office:20261027-amd64
USER root
LABEL org.coworkbench.verifier-context="0b0bca363c7c5d681a0311de951cbeffe5dfeb22339cbd5c78a3f015f7630423"
COPY verifier-payload/0b0bca363c7c5d681a0311de951cbeffe5dfeb22339cbd5c78a3f015f7630423.tar /tmp/verifier-payload.tar
RUN mkdir -p /tests && tar -xf /tmp/verifier-payload.tar -C /tests && rm /tmp/verifier-payload.tar && cd /tests && sha256sum --check context.sha256 && chmod +x /tests/test.sh && mkdir -p /logs/verifier
