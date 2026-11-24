FROM coworkbench/r50-office:20261027-amd64
USER root
LABEL org.coworkbench.verifier-context="deb75cf01d717e1cf1a0fba8ebe651e803b2d4f6735a5d98a155a3aa45c26f29"
COPY verifier-payload/deb75cf01d717e1cf1a0fba8ebe651e803b2d4f6735a5d98a155a3aa45c26f29.tar /tmp/verifier-payload.tar
RUN mkdir -p /tests && tar -xf /tmp/verifier-payload.tar -C /tests && rm /tmp/verifier-payload.tar && cd /tests && sha256sum --check context.sha256 && chmod +x /tests/test.sh && mkdir -p /logs/verifier
