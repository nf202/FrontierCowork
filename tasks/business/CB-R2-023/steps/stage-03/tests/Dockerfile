FROM coworkbench/r50-office:20261027-amd64
USER root
LABEL org.coworkbench.verifier-context="52ecb0afb41261d681123220f2fc3f41b6968e855e118808e5c7fe2f9fbf15b8"
COPY verifier-payload/52ecb0afb41261d681123220f2fc3f41b6968e855e118808e5c7fe2f9fbf15b8.tar /tmp/verifier.tar
RUN mkdir -p /tests /logs/verifier && tar -xf /tmp/verifier.tar -C /tests && cd /tests && sha256sum --check context.sha256 && chmod +x /tests/test.sh
