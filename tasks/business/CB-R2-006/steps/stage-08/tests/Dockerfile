FROM coworkbench/r50-office:20261027-amd64
USER root
LABEL org.coworkbench.verifier-context="79d6bc4eea6ff6622072ea2e345727b6a01627d6cfe974cb939a23931a5da687"
COPY verifier-payload/79d6bc4eea6ff6622072ea2e345727b6a01627d6cfe974cb939a23931a5da687.tar /tmp/verifier-payload.tar
RUN mkdir -p /tests && tar -xf /tmp/verifier-payload.tar -C /tests && rm /tmp/verifier-payload.tar && cd /tests && sha256sum --check context.sha256 && chmod +x /tests/test.sh && mkdir -p /logs/verifier
