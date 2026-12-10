FROM coworkbench/r50-office:20261027-amd64
USER root
LABEL org.coworkbench.verifier-context="c11193a1e54cd285b8a2762ddee8d85f1ed7dfabdd3725fc4db4ee66cddd1993"
COPY verifier-payload/c11193a1e54cd285b8a2762ddee8d85f1ed7dfabdd3725fc4db4ee66cddd1993.tar /tmp/verifier-payload.tar
RUN mkdir -p /tests && tar -xf /tmp/verifier-payload.tar -C /tests && rm /tmp/verifier-payload.tar && cd /tests && sha256sum --check context.sha256 && chmod +x /tests/test.sh && mkdir -p /logs/verifier
