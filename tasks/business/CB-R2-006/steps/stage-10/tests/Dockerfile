FROM coworkbench/r50-office:20261027-amd64
USER root
LABEL org.coworkbench.verifier-context="9f949c216b5ecc15215d2f53f7a3222d0654f76b7bfec56ba3055fcd963d5a82"
COPY verifier-payload/9f949c216b5ecc15215d2f53f7a3222d0654f76b7bfec56ba3055fcd963d5a82.tar /tmp/verifier-payload.tar
RUN mkdir -p /tests && tar -xf /tmp/verifier-payload.tar -C /tests && rm /tmp/verifier-payload.tar && cd /tests && sha256sum --check context.sha256 && chmod +x /tests/test.sh && mkdir -p /logs/verifier
