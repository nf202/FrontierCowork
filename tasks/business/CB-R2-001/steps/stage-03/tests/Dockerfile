FROM coworkbench/r50-office:20261027-amd64
USER root
LABEL org.coworkbench.verifier-context="4f6a507ca771d135e33362de72ce86ec8d9798d39810007376086b0b5ef188d4"
COPY verifier-payload/4f6a507ca771d135e33362de72ce86ec8d9798d39810007376086b0b5ef188d4.tar /tmp/verifier-payload.tar
RUN mkdir -p /tests && tar -xf /tmp/verifier-payload.tar -C /tests && rm /tmp/verifier-payload.tar && cd /tests && sha256sum --check context.sha256 && chmod +x /tests/test.sh && mkdir -p /logs/verifier
