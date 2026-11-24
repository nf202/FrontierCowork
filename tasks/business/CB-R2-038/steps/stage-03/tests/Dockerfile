FROM coworkbench/r50-office:20261027-amd64
USER root
LABEL org.coworkbench.verifier-context="8bf6921060719fe4b13fd4637aaff6df1053eecf2d39a78f5f0a3c51a3bc6192"
COPY verifier-payload/8bf6921060719fe4b13fd4637aaff6df1053eecf2d39a78f5f0a3c51a3bc6192.tar /tmp/verifier-payload.tar
RUN mkdir -p /tests && tar -xf /tmp/verifier-payload.tar -C /tests && rm /tmp/verifier-payload.tar && cd /tests && sha256sum --check context.sha256 && chmod +x /tests/test.sh && mkdir -p /logs/verifier
