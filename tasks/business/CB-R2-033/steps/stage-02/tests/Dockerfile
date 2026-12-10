FROM coworkbench/r50-office:20261027-amd64
USER root
LABEL org.coworkbench.verifier-context="baa890803dd55d3d1da39ac39bd7f08eb962de34bd44c5893b101dd72b8e3591"
COPY verifier-payload/baa890803dd55d3d1da39ac39bd7f08eb962de34bd44c5893b101dd72b8e3591.tar /tmp/verifier-payload.tar
RUN mkdir -p /tests && tar -xf /tmp/verifier-payload.tar -C /tests && rm /tmp/verifier-payload.tar && cd /tests && sha256sum --check context.sha256 && chmod +x /tests/test.sh && mkdir -p /logs/verifier
