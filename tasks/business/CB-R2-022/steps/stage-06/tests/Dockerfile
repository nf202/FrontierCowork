FROM coworkbench/r50-office:20261027-amd64
USER root
LABEL org.coworkbench.verifier-context="9c8af0792d84e1a7d75b23d7f5c7355ef7e2cacf18df23ed5db0b3127485fa39"
COPY verifier-payload/9c8af0792d84e1a7d75b23d7f5c7355ef7e2cacf18df23ed5db0b3127485fa39.tar /tmp/verifier-payload.tar
RUN mkdir -p /tests && tar -xf /tmp/verifier-payload.tar -C /tests && rm /tmp/verifier-payload.tar && cd /tests && sha256sum --check context.sha256 && chmod +x /tests/test.sh && mkdir -p /logs/verifier
