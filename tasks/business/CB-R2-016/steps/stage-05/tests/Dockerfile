FROM coworkbench/r50-office:20261027-amd64
USER root
LABEL org.coworkbench.verifier-context="7eaf2f694ebf6b2763292530328dfacdf4565761640008ec966b07f1dc10939f"
COPY verifier-payload/7eaf2f694ebf6b2763292530328dfacdf4565761640008ec966b07f1dc10939f.tar /tmp/verifier-payload.tar
RUN mkdir -p /tests && tar -xf /tmp/verifier-payload.tar -C /tests && rm /tmp/verifier-payload.tar && cd /tests && sha256sum --check context.sha256 && chmod +x /tests/test.sh && mkdir -p /logs/verifier
