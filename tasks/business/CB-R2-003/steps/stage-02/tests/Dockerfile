FROM coworkbench/r50-office:20261027-amd64
USER root
LABEL org.coworkbench.verifier-context="185cd86b37b7d596d70f616b9e8ccac506746862e18b2a4c71898ce272d3d138"
COPY verifier-payload/185cd86b37b7d596d70f616b9e8ccac506746862e18b2a4c71898ce272d3d138.tar /tmp/verifier-payload.tar
RUN mkdir -p /tests && tar -xf /tmp/verifier-payload.tar -C /tests && rm /tmp/verifier-payload.tar && cd /tests && sha256sum --check context.sha256 && chmod +x /tests/test.sh && mkdir -p /logs/verifier
