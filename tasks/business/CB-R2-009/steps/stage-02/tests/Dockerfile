FROM coworkbench/r50-office:20261027-amd64
USER root
LABEL org.coworkbench.verifier-context="fab43ddfb56731a8065f1920cccefdf9d500542271a7c405d146fc88f6e7fb6a"
COPY verifier-payload/fab43ddfb56731a8065f1920cccefdf9d500542271a7c405d146fc88f6e7fb6a.tar /tmp/verifier-payload.tar
RUN mkdir -p /tests && tar -xf /tmp/verifier-payload.tar -C /tests && rm /tmp/verifier-payload.tar && cd /tests && sha256sum --check context.sha256 && chmod +x /tests/test.sh && mkdir -p /logs/verifier
