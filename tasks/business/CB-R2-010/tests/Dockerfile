FROM coworkbench/r50-office:20261027-amd64
USER root
LABEL org.coworkbench.verifier-context="58042a957f5f4356990ddb2c3c53f66e880647d12d51097df72333b4a3b83cb7"
COPY verifier-payload/58042a957f5f4356990ddb2c3c53f66e880647d12d51097df72333b4a3b83cb7.tar /tmp/verifier-payload.tar
RUN mkdir -p /tests && tar -xf /tmp/verifier-payload.tar -C /tests && rm /tmp/verifier-payload.tar && cd /tests && sha256sum --check context.sha256 && chmod +x /tests/test.sh && mkdir -p /logs/verifier
