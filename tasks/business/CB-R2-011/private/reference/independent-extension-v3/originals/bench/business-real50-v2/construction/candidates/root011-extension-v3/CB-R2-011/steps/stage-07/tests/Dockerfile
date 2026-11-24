FROM coworkbench/r50-office:20261027-amd64
USER root
LABEL org.coworkbench.verifier-context="c1c339e5e516db5f11e47c67f9ef24b419718f8f625cd745fc45732a6a973608"
COPY verifier-payload/c1c339e5e516db5f11e47c67f9ef24b419718f8f625cd745fc45732a6a973608.tar /tmp/verifier-payload.tar
RUN mkdir -p /tests && tar -xf /tmp/verifier-payload.tar -C /tests && rm /tmp/verifier-payload.tar && cd /tests && sha256sum --check context.sha256 && chmod +x /tests/test.sh && mkdir -p /logs/verifier
