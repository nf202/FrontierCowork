FROM coworkbench/r50-office:20261027-amd64
USER root
LABEL org.coworkbench.verifier-context="258296536e6ac410e0f9f4069fadbe99ac4a5065fa3dbb34e7c4f5cba39c0edb"
COPY verifier-payload/258296536e6ac410e0f9f4069fadbe99ac4a5065fa3dbb34e7c4f5cba39c0edb.tar /tmp/verifier-payload.tar
RUN mkdir -p /tests && tar -xf /tmp/verifier-payload.tar -C /tests && rm /tmp/verifier-payload.tar && cd /tests && sha256sum --check context.sha256 && chmod +x /tests/test.sh && mkdir -p /logs/verifier
