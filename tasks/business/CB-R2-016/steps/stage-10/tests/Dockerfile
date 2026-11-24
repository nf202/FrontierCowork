FROM coworkbench/r50-office:20261027-amd64
USER root
LABEL org.coworkbench.verifier-context="fcc286abefbcb20ce8ad64c42a69cc93c6c032c6e9c480050d70fe44eee3adce"
COPY verifier-payload/fcc286abefbcb20ce8ad64c42a69cc93c6c032c6e9c480050d70fe44eee3adce.tar /tmp/verifier-payload.tar
RUN mkdir -p /tests && tar -xf /tmp/verifier-payload.tar -C /tests && rm /tmp/verifier-payload.tar && cd /tests && sha256sum --check context.sha256 && chmod +x /tests/test.sh && mkdir -p /logs/verifier
