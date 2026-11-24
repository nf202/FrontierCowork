FROM coworkbench/r50-office:20261027-amd64
USER root
LABEL org.coworkbench.verifier-context="56d8df1afde4aaae5e50f1f24c25358d5d7fd131104fc473a985f98b59f2fe55"
COPY verifier-payload/56d8df1afde4aaae5e50f1f24c25358d5d7fd131104fc473a985f98b59f2fe55.tar /tmp/verifier-payload.tar
RUN mkdir -p /tests && tar -xf /tmp/verifier-payload.tar -C /tests && rm /tmp/verifier-payload.tar && cd /tests && sha256sum --check context.sha256 && chmod +x /tests/test.sh && mkdir -p /logs/verifier
