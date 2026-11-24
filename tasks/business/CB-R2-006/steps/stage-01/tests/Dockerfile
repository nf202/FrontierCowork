FROM coworkbench/r50-office:20261027-amd64
USER root
LABEL org.coworkbench.verifier-context="9b27e081a12eb68c4dcca8666075d8858609d669dc62a621ccb45a65c3a6ad2f"
COPY verifier-payload/9b27e081a12eb68c4dcca8666075d8858609d669dc62a621ccb45a65c3a6ad2f.tar /tmp/verifier-payload.tar
RUN mkdir -p /tests && tar -xf /tmp/verifier-payload.tar -C /tests && rm /tmp/verifier-payload.tar && cd /tests && sha256sum --check context.sha256 && chmod +x /tests/test.sh && mkdir -p /logs/verifier
