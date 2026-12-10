FROM coworkbench/r50-office:20261027-amd64
USER root
LABEL org.coworkbench.verifier-context="01dde6775f277a280521968b272654b1a266e07541bcf6d0c40c36eb9cab6524"
COPY verifier-payload/01dde6775f277a280521968b272654b1a266e07541bcf6d0c40c36eb9cab6524.tar /tmp/verifier-payload.tar
RUN mkdir -p /tests && tar -xf /tmp/verifier-payload.tar -C /tests && rm /tmp/verifier-payload.tar && cd /tests && sha256sum --check context.sha256 && chmod +x /tests/test.sh && mkdir -p /logs/verifier
