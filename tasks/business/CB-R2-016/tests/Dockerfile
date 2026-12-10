FROM coworkbench/r50-office:20261027-amd64
USER root
LABEL org.coworkbench.verifier-context="2557d22d5a1938adc5877bfc68b86689adf745a0d02c5cee381568c40df60446"
COPY verifier-payload/2557d22d5a1938adc5877bfc68b86689adf745a0d02c5cee381568c40df60446.tar /tmp/verifier-payload.tar
RUN mkdir -p /tests && tar -xf /tmp/verifier-payload.tar -C /tests && rm /tmp/verifier-payload.tar && cd /tests && sha256sum --check context.sha256 && chmod +x /tests/test.sh && mkdir -p /logs/verifier
