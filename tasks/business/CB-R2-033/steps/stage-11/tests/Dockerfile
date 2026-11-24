FROM coworkbench/r50-office:20261027-amd64
USER root
LABEL org.coworkbench.verifier-context="b86cb6b9bdb7203954195c9d816a5f02363da3d08a9c7dd4f1a1616a42178cbe"
COPY verifier-payload/b86cb6b9bdb7203954195c9d816a5f02363da3d08a9c7dd4f1a1616a42178cbe.tar /tmp/verifier-payload.tar
RUN mkdir -p /tests && tar -xf /tmp/verifier-payload.tar -C /tests && rm /tmp/verifier-payload.tar && cd /tests && sha256sum --check context.sha256 && chmod +x /tests/test.sh && mkdir -p /logs/verifier
