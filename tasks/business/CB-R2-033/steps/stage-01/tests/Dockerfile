FROM coworkbench/r50-office:20261027-amd64
USER root
LABEL org.coworkbench.verifier-context="72a806bf723331c5a4532a54f46be0986148b51717545d0bcbde81ae0ed3ba21"
COPY verifier-payload/72a806bf723331c5a4532a54f46be0986148b51717545d0bcbde81ae0ed3ba21.tar /tmp/verifier-payload.tar
RUN mkdir -p /tests && tar -xf /tmp/verifier-payload.tar -C /tests && rm /tmp/verifier-payload.tar && cd /tests && sha256sum --check context.sha256 && chmod +x /tests/test.sh && mkdir -p /logs/verifier
