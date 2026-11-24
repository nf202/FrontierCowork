FROM coworkbench/r50-office:20261027-amd64
USER root
LABEL org.coworkbench.verifier-context="546e77098d28153a57349190d546d6cf5dc173f1187bb27cf6af8013321e2988"
COPY verifier-payload/546e77098d28153a57349190d546d6cf5dc173f1187bb27cf6af8013321e2988.tar /tmp/verifier-payload.tar
RUN mkdir -p /tests && tar -xf /tmp/verifier-payload.tar -C /tests && rm /tmp/verifier-payload.tar && cd /tests && sha256sum --check context.sha256 && chmod +x /tests/test.sh && mkdir -p /logs/verifier
