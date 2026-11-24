FROM coworkbench/r50-office:20261027-amd64
USER root
LABEL org.coworkbench.verifier-context="6843c7a84ae99acd513e9f73f1daa91817eadab14e1708e6d49f7f2e078a7ecb"
COPY verifier-payload/6843c7a84ae99acd513e9f73f1daa91817eadab14e1708e6d49f7f2e078a7ecb.tar /tmp/verifier-payload.tar
RUN mkdir -p /tests && tar -xf /tmp/verifier-payload.tar -C /tests && rm /tmp/verifier-payload.tar && cd /tests && sha256sum --check context.sha256 && chmod +x /tests/test.sh && mkdir -p /logs/verifier
