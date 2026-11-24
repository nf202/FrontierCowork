FROM coworkbench/r50-office:20261027-amd64
USER root
LABEL org.coworkbench.verifier-context="1bdd43b0cd77af0d450df02fb6285066d5bc50a95f84042a05520655c0fb1ed4"
COPY verifier-payload/1bdd43b0cd77af0d450df02fb6285066d5bc50a95f84042a05520655c0fb1ed4.tar /tmp/verifier-payload.tar
RUN mkdir -p /tests && tar -xf /tmp/verifier-payload.tar -C /tests && rm /tmp/verifier-payload.tar && cd /tests && sha256sum --check context.sha256 && chmod +x /tests/test.sh && mkdir -p /logs/verifier
