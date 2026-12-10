FROM coworkbench/r50-office:20261027-amd64
USER root
LABEL org.coworkbench.verifier-context="dfe7e5442ea12c407dee67261bdff42adeeceff984756325072a81ba95a212ef"
COPY verifier-payload/dfe7e5442ea12c407dee67261bdff42adeeceff984756325072a81ba95a212ef.tar /tmp/verifier-payload.tar
RUN mkdir -p /tests && tar -xf /tmp/verifier-payload.tar -C /tests && rm /tmp/verifier-payload.tar && cd /tests && sha256sum --check context.sha256 && chmod +x /tests/test.sh && mkdir -p /logs/verifier
