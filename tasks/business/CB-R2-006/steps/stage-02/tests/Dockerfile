FROM coworkbench/r50-office:20261027-amd64
USER root
LABEL org.coworkbench.verifier-context="6c6ce303f93afba03aecd7c59378b15f905ac24bb93e303d7b03ee007ffe456f"
COPY verifier-payload/6c6ce303f93afba03aecd7c59378b15f905ac24bb93e303d7b03ee007ffe456f.tar /tmp/verifier-payload.tar
RUN mkdir -p /tests && tar -xf /tmp/verifier-payload.tar -C /tests && rm /tmp/verifier-payload.tar && cd /tests && sha256sum --check context.sha256 && chmod +x /tests/test.sh && mkdir -p /logs/verifier
