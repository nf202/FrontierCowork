FROM coworkbench/r50-office:20261027-amd64
USER root
LABEL org.coworkbench.verifier-context="88648a8504c7c312697830bc7ef6da6c431c57e9c166f350d72b6a8d5858c5fb"
COPY verifier-payload/88648a8504c7c312697830bc7ef6da6c431c57e9c166f350d72b6a8d5858c5fb.tar /tmp/verifier-payload.tar
RUN mkdir -p /tests && tar -xf /tmp/verifier-payload.tar -C /tests && rm /tmp/verifier-payload.tar && cd /tests && sha256sum --check context.sha256 && chmod +x /tests/test.sh && mkdir -p /logs/verifier
