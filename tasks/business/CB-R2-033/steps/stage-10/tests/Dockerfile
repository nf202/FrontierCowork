FROM coworkbench/r50-office:20261027-amd64
USER root
LABEL org.coworkbench.verifier-context="3af82ce92638ad2730dacd3daa35f8bf0e58934fdeb8ebbc19305f1b4de5a097"
COPY verifier-payload/3af82ce92638ad2730dacd3daa35f8bf0e58934fdeb8ebbc19305f1b4de5a097.tar /tmp/verifier-payload.tar
RUN mkdir -p /tests && tar -xf /tmp/verifier-payload.tar -C /tests && rm /tmp/verifier-payload.tar && cd /tests && sha256sum --check context.sha256 && chmod +x /tests/test.sh && mkdir -p /logs/verifier
