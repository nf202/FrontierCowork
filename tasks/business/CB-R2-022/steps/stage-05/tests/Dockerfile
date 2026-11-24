FROM coworkbench/r50-office:20261027-amd64
USER root
LABEL org.coworkbench.verifier-context="0ef4ea7c1394dbd9307752dc287055a8f670816263f2ab8b794ae0abcd500ff2"
COPY verifier-payload/0ef4ea7c1394dbd9307752dc287055a8f670816263f2ab8b794ae0abcd500ff2.tar /tmp/verifier-payload.tar
RUN mkdir -p /tests && tar -xf /tmp/verifier-payload.tar -C /tests && rm /tmp/verifier-payload.tar && cd /tests && sha256sum --check context.sha256 && chmod +x /tests/test.sh && mkdir -p /logs/verifier
