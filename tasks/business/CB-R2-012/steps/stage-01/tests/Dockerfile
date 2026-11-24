FROM coworkbench/r50-office:20261027-amd64
USER root
LABEL org.coworkbench.verifier-context="3beb9b515c70c3f7996447249320ebae3b71504466b30d6db04699e74220ea64"
COPY verifier-payload/3beb9b515c70c3f7996447249320ebae3b71504466b30d6db04699e74220ea64.tar /tmp/verifier-payload.tar
RUN mkdir -p /tests && tar -xf /tmp/verifier-payload.tar -C /tests && rm /tmp/verifier-payload.tar && cd /tests && sha256sum --check context.sha256 && chmod +x /tests/test.sh && mkdir -p /logs/verifier
