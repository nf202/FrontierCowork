FROM coworkbench/r50-office:20261027-amd64
USER root
LABEL org.coworkbench.verifier-context="65b8a43ef663bbc3aeea67fc589c0c44d43c83db89c9ad1caa8e065508efd371"
COPY verifier-payload/65b8a43ef663bbc3aeea67fc589c0c44d43c83db89c9ad1caa8e065508efd371.tar /tmp/verifier-payload.tar
RUN mkdir -p /tests && tar -xf /tmp/verifier-payload.tar -C /tests && rm /tmp/verifier-payload.tar && cd /tests && sha256sum --check context.sha256 && chmod +x /tests/test.sh && mkdir -p /logs/verifier
