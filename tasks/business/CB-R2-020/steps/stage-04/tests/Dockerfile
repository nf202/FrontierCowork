FROM coworkbench/r50-office:20261027-amd64
USER root
LABEL org.coworkbench.verifier-context="ccaa82e07c9bdd9dd8f2fef89a31cc66311c8ab25ae632d79b13bc165e6b8bea"
COPY verifier-payload/ccaa82e07c9bdd9dd8f2fef89a31cc66311c8ab25ae632d79b13bc165e6b8bea.tar /tmp/verifier-payload.tar
RUN mkdir -p /tests && tar -xf /tmp/verifier-payload.tar -C /tests && rm /tmp/verifier-payload.tar && cd /tests && sha256sum --check context.sha256 && chmod +x /tests/test.sh && mkdir -p /logs/verifier
