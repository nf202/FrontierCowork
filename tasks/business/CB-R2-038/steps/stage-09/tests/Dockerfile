FROM coworkbench/r50-office:20261027-amd64
USER root
LABEL org.coworkbench.verifier-context="a20bd8dcda8f716d1a324be398dc2cdafb08441f7550d7bb89c4c15e95446454"
COPY verifier-payload/a20bd8dcda8f716d1a324be398dc2cdafb08441f7550d7bb89c4c15e95446454.tar /tmp/verifier-payload.tar
RUN mkdir -p /tests && tar -xf /tmp/verifier-payload.tar -C /tests && rm /tmp/verifier-payload.tar && cd /tests && sha256sum --check context.sha256 && chmod +x /tests/test.sh && mkdir -p /logs/verifier
