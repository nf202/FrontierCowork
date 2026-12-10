FROM coworkbench/r50-office:20261027-amd64
USER root
LABEL org.coworkbench.verifier-context="0cc104162129ed6db6aebd391b00ad895dae056b54cec61fceaccff5a4716c88"
COPY verifier-payload/0cc104162129ed6db6aebd391b00ad895dae056b54cec61fceaccff5a4716c88.tar /tmp/verifier-payload.tar
RUN mkdir -p /tests && tar -xf /tmp/verifier-payload.tar -C /tests && rm /tmp/verifier-payload.tar && cd /tests && sha256sum --check context.sha256 && chmod +x /tests/test.sh && mkdir -p /logs/verifier
