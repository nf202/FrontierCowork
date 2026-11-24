FROM coworkbench/r50-office:20261027-amd64
USER root
LABEL org.coworkbench.verifier-context="679c243638d9ccbdf52f8b652d00b189e7fe46264512c7de8ad4fc2641ff3c5b"
COPY verifier-payload/679c243638d9ccbdf52f8b652d00b189e7fe46264512c7de8ad4fc2641ff3c5b.tar /tmp/verifier-payload.tar
RUN mkdir -p /tests && tar -xf /tmp/verifier-payload.tar -C /tests && rm /tmp/verifier-payload.tar && cd /tests && sha256sum --check context.sha256 && chmod +x /tests/test.sh && mkdir -p /logs/verifier
