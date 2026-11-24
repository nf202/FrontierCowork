FROM coworkbench/r50-office:20261027-amd64
USER root
LABEL org.coworkbench.verifier-context="e12859488ac1edaf644165223da1ad2fa12bbeb70a12586a266a4d7c3a805201"
COPY verifier-payload/e12859488ac1edaf644165223da1ad2fa12bbeb70a12586a266a4d7c3a805201.tar /tmp/verifier-payload.tar
RUN mkdir -p /tests && tar -xf /tmp/verifier-payload.tar -C /tests && rm /tmp/verifier-payload.tar && cd /tests && sha256sum --check context.sha256 && chmod +x /tests/test.sh && mkdir -p /logs/verifier
