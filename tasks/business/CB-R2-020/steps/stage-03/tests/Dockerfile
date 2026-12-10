FROM coworkbench/r50-office:20261027-amd64
USER root
LABEL org.coworkbench.verifier-context="4e66c72a7ce355e441d3c25219d36a2d8ad68b2a02f859c6baad5db816935a3d"
COPY verifier-payload/4e66c72a7ce355e441d3c25219d36a2d8ad68b2a02f859c6baad5db816935a3d.tar /tmp/verifier-payload.tar
RUN mkdir -p /tests && tar -xf /tmp/verifier-payload.tar -C /tests && rm /tmp/verifier-payload.tar && cd /tests && sha256sum --check context.sha256 && chmod +x /tests/test.sh && mkdir -p /logs/verifier
