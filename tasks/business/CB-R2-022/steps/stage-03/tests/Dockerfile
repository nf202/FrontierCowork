FROM coworkbench/r50-office:20261027-amd64
USER root
LABEL org.coworkbench.verifier-context="4453fc558968b400f2e61327b4356b1a498d281be6b29aa5f842503bf38ec613"
COPY verifier-payload/4453fc558968b400f2e61327b4356b1a498d281be6b29aa5f842503bf38ec613.tar /tmp/verifier-payload.tar
RUN mkdir -p /tests && tar -xf /tmp/verifier-payload.tar -C /tests && rm /tmp/verifier-payload.tar && cd /tests && sha256sum --check context.sha256 && chmod +x /tests/test.sh && mkdir -p /logs/verifier
