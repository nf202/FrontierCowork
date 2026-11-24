FROM coworkbench/r50-office:20261027-amd64
USER root
LABEL org.coworkbench.verifier-context="0d983f6140f6941de4877336d41f3a1edc03ff02d069fdcb7e1ed43a25d50e3b"
COPY verifier-payload/0d983f6140f6941de4877336d41f3a1edc03ff02d069fdcb7e1ed43a25d50e3b.tar /tmp/verifier-payload.tar
RUN mkdir -p /tests && tar -xf /tmp/verifier-payload.tar -C /tests && rm /tmp/verifier-payload.tar && cd /tests && sha256sum --check context.sha256 && chmod +x /tests/test.sh && mkdir -p /logs/verifier
