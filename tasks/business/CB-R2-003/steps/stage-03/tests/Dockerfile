FROM coworkbench/r50-office:20261027-amd64
USER root
LABEL org.coworkbench.verifier-context="a2c249206566a06d549d778b61e682121ee36eb615921c9840863889f0903777"
COPY verifier-payload/a2c249206566a06d549d778b61e682121ee36eb615921c9840863889f0903777.tar /tmp/verifier-payload.tar
RUN mkdir -p /tests && tar -xf /tmp/verifier-payload.tar -C /tests && rm /tmp/verifier-payload.tar && cd /tests && sha256sum --check context.sha256 && chmod +x /tests/test.sh && mkdir -p /logs/verifier
