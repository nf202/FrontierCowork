FROM coworkbench/r50-office:20261027-amd64
USER root
LABEL org.coworkbench.verifier-context="44216c3763e9f1e2580441a7a37df1c8277b327639b69e77867f1df39c7de4d2"
COPY verifier-payload/44216c3763e9f1e2580441a7a37df1c8277b327639b69e77867f1df39c7de4d2.tar /tmp/verifier-payload.tar
RUN mkdir -p /tests && tar -xf /tmp/verifier-payload.tar -C /tests && rm /tmp/verifier-payload.tar && cd /tests && sha256sum --check context.sha256 && chmod +x /tests/test.sh && mkdir -p /logs/verifier
