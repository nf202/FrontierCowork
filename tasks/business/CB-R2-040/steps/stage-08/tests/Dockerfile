FROM coworkbench/r50-office:20261027-amd64
USER root
LABEL org.coworkbench.verifier-context="51a20e6f0f0d257bb3a23b49457083f215785b810a62025a78f69188325d0124"
COPY verifier-payload/51a20e6f0f0d257bb3a23b49457083f215785b810a62025a78f69188325d0124.tar /tmp/verifier-payload.tar
RUN mkdir -p /tests && tar -xf /tmp/verifier-payload.tar -C /tests && rm /tmp/verifier-payload.tar && cd /tests && sha256sum --check context.sha256 && chmod +x /tests/test.sh && mkdir -p /logs/verifier
