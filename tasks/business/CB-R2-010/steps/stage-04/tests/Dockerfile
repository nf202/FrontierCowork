FROM coworkbench/r50-office:20261027-amd64
USER root
LABEL org.coworkbench.verifier-context="8be1d631bdc5d9e895ad73364d91d8d30f2433e4d45ef4fa44f013996685511d"
COPY verifier-payload/8be1d631bdc5d9e895ad73364d91d8d30f2433e4d45ef4fa44f013996685511d.tar /tmp/verifier-payload.tar
RUN mkdir -p /tests && tar -xf /tmp/verifier-payload.tar -C /tests && rm /tmp/verifier-payload.tar && cd /tests && sha256sum --check context.sha256 && chmod +x /tests/test.sh && mkdir -p /logs/verifier
