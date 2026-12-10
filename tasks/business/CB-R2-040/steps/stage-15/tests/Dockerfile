FROM coworkbench/r50-office:20261027-amd64
USER root
LABEL org.coworkbench.verifier-context="3ab6199329f6f256e2803c2a0a06dfd3a0c5ed210312bcc0fbbdd90462d224f3"
COPY verifier-payload/3ab6199329f6f256e2803c2a0a06dfd3a0c5ed210312bcc0fbbdd90462d224f3.tar /tmp/verifier-payload.tar
RUN mkdir -p /tests && tar -xf /tmp/verifier-payload.tar -C /tests && rm /tmp/verifier-payload.tar && cd /tests && sha256sum --check context.sha256 && chmod +x /tests/test.sh && mkdir -p /logs/verifier
