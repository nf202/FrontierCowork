FROM coworkbench/r50-office:20261027-amd64
USER root
LABEL org.coworkbench.verifier-context="8eb4218d3760ff9eef13b72c8baa1e23b5edc246f54ff95f76bd067881afb5da"
COPY verifier-payload/8eb4218d3760ff9eef13b72c8baa1e23b5edc246f54ff95f76bd067881afb5da.tar /tmp/verifier-payload.tar
RUN mkdir -p /tests && tar -xf /tmp/verifier-payload.tar -C /tests && rm /tmp/verifier-payload.tar && cd /tests && sha256sum --check context.sha256 && chmod +x /tests/test.sh && mkdir -p /logs/verifier
