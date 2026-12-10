FROM coworkbench/r50-office:20261027-amd64
USER root
LABEL org.coworkbench.verifier-context="82a9122c4e187190343657dc3c29c2ff415262b41c4ed6850a32aaae07e69ae7"
COPY verifier-payload/82a9122c4e187190343657dc3c29c2ff415262b41c4ed6850a32aaae07e69ae7.tar /tmp/verifier-payload.tar
RUN mkdir -p /tests && tar -xf /tmp/verifier-payload.tar -C /tests && rm /tmp/verifier-payload.tar && cd /tests && sha256sum --check context.sha256 && chmod +x /tests/test.sh && mkdir -p /logs/verifier
