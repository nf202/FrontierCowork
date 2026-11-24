FROM coworkbench/r50-office:20261027-amd64
USER root
LABEL org.coworkbench.verifier-context="c00fbc76b7b6b988966d8ab094f31ba1ce71876f2875bde7b9f1a5b99c45d90a"
COPY verifier-payload/c00fbc76b7b6b988966d8ab094f31ba1ce71876f2875bde7b9f1a5b99c45d90a.tar /tmp/verifier-payload.tar
RUN mkdir -p /tests && tar -xf /tmp/verifier-payload.tar -C /tests && rm /tmp/verifier-payload.tar && cd /tests && sha256sum --check context.sha256 && chmod +x /tests/test.sh && mkdir -p /logs/verifier
