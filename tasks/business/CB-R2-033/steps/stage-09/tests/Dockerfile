FROM coworkbench/r50-office:20261027-amd64
USER root
LABEL org.coworkbench.verifier-context="475694f270671e5c773d21c8465d50bec6bcb94af5616248867e1ecbba6e0dac"
COPY verifier-payload/475694f270671e5c773d21c8465d50bec6bcb94af5616248867e1ecbba6e0dac.tar /tmp/verifier-payload.tar
RUN mkdir -p /tests && tar -xf /tmp/verifier-payload.tar -C /tests && rm /tmp/verifier-payload.tar && cd /tests && sha256sum --check context.sha256 && chmod +x /tests/test.sh && mkdir -p /logs/verifier
