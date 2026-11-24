FROM coworkbench/r50-office:20261027-amd64
USER root
LABEL org.coworkbench.verifier-context="b9debc0c4c84849d08f8102914d4e52c4b78dbadb81daa923d723ce1c2a20711"
COPY verifier-payload/b9debc0c4c84849d08f8102914d4e52c4b78dbadb81daa923d723ce1c2a20711.tar /tmp/verifier-payload.tar
RUN mkdir -p /tests && tar -xf /tmp/verifier-payload.tar -C /tests && rm /tmp/verifier-payload.tar && cd /tests && sha256sum --check context.sha256 && chmod +x /tests/test.sh && mkdir -p /logs/verifier
