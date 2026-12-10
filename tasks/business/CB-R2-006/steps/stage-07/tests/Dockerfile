FROM coworkbench/r50-office:20261027-amd64
USER root
LABEL org.coworkbench.verifier-context="692a566e04b7d180268903ee88e94f05f719721943b636b17fd7cf8f3779d582"
COPY verifier-payload/692a566e04b7d180268903ee88e94f05f719721943b636b17fd7cf8f3779d582.tar /tmp/verifier-payload.tar
RUN mkdir -p /tests && tar -xf /tmp/verifier-payload.tar -C /tests && rm /tmp/verifier-payload.tar && cd /tests && sha256sum --check context.sha256 && chmod +x /tests/test.sh && mkdir -p /logs/verifier
