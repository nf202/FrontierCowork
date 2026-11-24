FROM coworkbench/r50-office:20261027-amd64
USER root
LABEL org.coworkbench.verifier-context="66a275b56e57ae7a49741207c12a48321779f9bccf9e7535360e3932dd4b913e"
COPY verifier-payload/66a275b56e57ae7a49741207c12a48321779f9bccf9e7535360e3932dd4b913e.tar /tmp/verifier-payload.tar
RUN mkdir -p /tests && tar -xf /tmp/verifier-payload.tar -C /tests && rm /tmp/verifier-payload.tar && cd /tests && sha256sum --check context.sha256 && chmod +x /tests/test.sh && mkdir -p /logs/verifier
