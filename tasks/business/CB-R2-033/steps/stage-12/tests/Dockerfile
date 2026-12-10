FROM coworkbench/r50-office:20261027-amd64
USER root
LABEL org.coworkbench.verifier-context="35f7d47cfc9ae666545cded915a98ba3acdda3642a9e881d9475bac3c383ba72"
COPY verifier-payload/35f7d47cfc9ae666545cded915a98ba3acdda3642a9e881d9475bac3c383ba72.tar /tmp/verifier-payload.tar
RUN mkdir -p /tests && tar -xf /tmp/verifier-payload.tar -C /tests && rm /tmp/verifier-payload.tar && cd /tests && sha256sum --check context.sha256 && chmod +x /tests/test.sh && mkdir -p /logs/verifier
