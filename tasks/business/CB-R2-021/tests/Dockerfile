FROM coworkbench/r50-office:20261027-amd64
USER root
LABEL org.coworkbench.verifier-context="240c00f8f1502327264859911ea0386a3191f9223ee9eafb03cc066b9c42b4ca"
COPY verifier-payload/240c00f8f1502327264859911ea0386a3191f9223ee9eafb03cc066b9c42b4ca.tar /tmp/verifier-payload.tar
RUN mkdir -p /tests && tar -xf /tmp/verifier-payload.tar -C /tests && rm /tmp/verifier-payload.tar && cd /tests && sha256sum --check context.sha256 && chmod +x /tests/test.sh && mkdir -p /logs/verifier
