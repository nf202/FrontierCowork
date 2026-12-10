FROM coworkbench/r50-office:20261027-amd64
USER root
LABEL org.coworkbench.verifier-context="7ffeb8bf5b90babfa3afc499907d37c8a6617219fa456cd87831273c956e951f"
COPY verifier-payload/7ffeb8bf5b90babfa3afc499907d37c8a6617219fa456cd87831273c956e951f.tar /tmp/verifier-payload.tar
RUN mkdir -p /tests && tar -xf /tmp/verifier-payload.tar -C /tests && rm /tmp/verifier-payload.tar && cd /tests && sha256sum --check context.sha256 && chmod +x /tests/test.sh && mkdir -p /logs/verifier
