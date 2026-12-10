FROM coworkbench/r50-office:20261027-amd64
USER root
LABEL org.coworkbench.verifier-context="ee1d98b61494f75c3177981c3477de1b218fe22658a775faa45e5e6dfd73fbc2"
COPY verifier-payload/ee1d98b61494f75c3177981c3477de1b218fe22658a775faa45e5e6dfd73fbc2.tar /tmp/verifier-payload.tar
RUN mkdir -p /tests && tar -xf /tmp/verifier-payload.tar -C /tests && rm /tmp/verifier-payload.tar && cd /tests && sha256sum --check context.sha256 && chmod +x /tests/test.sh && mkdir -p /logs/verifier
