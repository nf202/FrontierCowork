FROM coworkbench/r50-office:20261027-amd64
USER root
LABEL org.coworkbench.verifier-context="f8868045426424fdf4656291c2b796c04669276f8230dc9f6ec2561438bafadd"
COPY verifier-payload/f8868045426424fdf4656291c2b796c04669276f8230dc9f6ec2561438bafadd.tar /tmp/verifier-payload.tar
RUN mkdir -p /tests && tar -xf /tmp/verifier-payload.tar -C /tests && rm /tmp/verifier-payload.tar && cd /tests && sha256sum --check context.sha256 && chmod +x /tests/test.sh && mkdir -p /logs/verifier
