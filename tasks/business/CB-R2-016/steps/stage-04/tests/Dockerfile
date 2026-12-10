FROM coworkbench/r50-office:20261027-amd64
USER root
LABEL org.coworkbench.verifier-context="4c75f1891e7c04733e08d125bf70fc662d51df888f88febcdcd158879eebd0b2"
COPY verifier-payload/4c75f1891e7c04733e08d125bf70fc662d51df888f88febcdcd158879eebd0b2.tar /tmp/verifier-payload.tar
RUN mkdir -p /tests && tar -xf /tmp/verifier-payload.tar -C /tests && rm /tmp/verifier-payload.tar && cd /tests && sha256sum --check context.sha256 && chmod +x /tests/test.sh && mkdir -p /logs/verifier
