FROM coworkbench/r50-office:20261027-amd64
USER root
LABEL org.coworkbench.verifier-context="a7aa88fdb7edb54611cb8d0ff2be84ee3823452ba4b40f4797d39708331dcf64"
COPY verifier-payload/a7aa88fdb7edb54611cb8d0ff2be84ee3823452ba4b40f4797d39708331dcf64.tar /tmp/verifier-payload.tar
RUN mkdir -p /tests && tar -xf /tmp/verifier-payload.tar -C /tests && rm /tmp/verifier-payload.tar && cd /tests && sha256sum --check context.sha256 && chmod +x /tests/test.sh && mkdir -p /logs/verifier
