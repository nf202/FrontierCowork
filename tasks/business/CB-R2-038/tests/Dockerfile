FROM coworkbench/r50-office:20261027-amd64
USER root
LABEL org.coworkbench.verifier-context="81667a23db7600f7833e38e26900249a2dbc3c3481492c45401fac08835904a6"
COPY verifier-payload/81667a23db7600f7833e38e26900249a2dbc3c3481492c45401fac08835904a6.tar /tmp/verifier-payload.tar
RUN mkdir -p /tests && tar -xf /tmp/verifier-payload.tar -C /tests && rm /tmp/verifier-payload.tar && cd /tests && sha256sum --check context.sha256 && chmod +x /tests/test.sh && mkdir -p /logs/verifier
