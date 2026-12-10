FROM coworkbench/r50-office:20261027-amd64
USER root
LABEL org.coworkbench.verifier-context="d27ea8017e517dff45cf7423c9c82913648b3651999c14721e5487158e8c5382"
COPY verifier-payload/d27ea8017e517dff45cf7423c9c82913648b3651999c14721e5487158e8c5382.tar /tmp/verifier-payload.tar
RUN mkdir -p /tests && tar -xf /tmp/verifier-payload.tar -C /tests && rm /tmp/verifier-payload.tar && cd /tests && sha256sum --check context.sha256 && chmod +x /tests/test.sh && mkdir -p /logs/verifier
