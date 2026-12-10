FROM coworkbench/r50-office:20261027-amd64
USER root
LABEL org.coworkbench.verifier-context="fd1c3d8de096ef334489d20ce66447c5795660476e810eefd3eca0bf7709541c"
COPY verifier-payload/fd1c3d8de096ef334489d20ce66447c5795660476e810eefd3eca0bf7709541c.tar /tmp/verifier-payload.tar
RUN mkdir -p /tests && tar -xf /tmp/verifier-payload.tar -C /tests && rm /tmp/verifier-payload.tar && cd /tests && sha256sum --check context.sha256 && chmod +x /tests/test.sh && mkdir -p /logs/verifier
