FROM coworkbench/r50-office:20261027-amd64
USER root
LABEL org.coworkbench.verifier-context="4caa99c1e63875f60746ddf87d2a12341ef732b7d50f4a0f282a5de91e9ddb71"
COPY verifier-payload/4caa99c1e63875f60746ddf87d2a12341ef732b7d50f4a0f282a5de91e9ddb71.tar /tmp/verifier-payload.tar
RUN mkdir -p /tests && tar -xf /tmp/verifier-payload.tar -C /tests && rm /tmp/verifier-payload.tar && cd /tests && sha256sum --check context.sha256 && chmod +x /tests/test.sh && mkdir -p /logs/verifier
