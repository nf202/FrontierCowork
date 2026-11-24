FROM coworkbench/r50-office:20261027-amd64
USER root
LABEL org.coworkbench.verifier-context="7dafc60745ca02e8ca120314931436e002187860207154e0ba3778b210fb22dc"
COPY verifier-payload/7dafc60745ca02e8ca120314931436e002187860207154e0ba3778b210fb22dc.tar /tmp/verifier-payload.tar
RUN mkdir -p /tests && tar -xf /tmp/verifier-payload.tar -C /tests && rm /tmp/verifier-payload.tar && cd /tests && sha256sum --check context.sha256 && chmod +x /tests/test.sh && mkdir -p /logs/verifier
