FROM coworkbench/r50-office:20261027-amd64
USER root
LABEL org.coworkbench.verifier-context="df97a3f5e7ac2c261f0c9e38b2cff267854ae64e87f889546a0b50db58a47277"
COPY verifier-payload/df97a3f5e7ac2c261f0c9e38b2cff267854ae64e87f889546a0b50db58a47277.tar /tmp/verifier-payload.tar
RUN mkdir -p /tests && tar -xf /tmp/verifier-payload.tar -C /tests && rm /tmp/verifier-payload.tar && cd /tests && sha256sum --check context.sha256 && chmod +x /tests/test.sh && mkdir -p /logs/verifier
