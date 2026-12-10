FROM coworkbench/r50-office:20261027-amd64
USER root
LABEL org.coworkbench.verifier-context="be2f28bce303b1b104fbe7c8a5857627d8aa55d0fbf224220b1b7c4348b6ed72"
COPY verifier-payload/be2f28bce303b1b104fbe7c8a5857627d8aa55d0fbf224220b1b7c4348b6ed72.tar /tmp/verifier-payload.tar
RUN mkdir -p /tests && tar -xf /tmp/verifier-payload.tar -C /tests && rm /tmp/verifier-payload.tar && cd /tests && sha256sum --check context.sha256 && chmod +x /tests/test.sh && mkdir -p /logs/verifier
