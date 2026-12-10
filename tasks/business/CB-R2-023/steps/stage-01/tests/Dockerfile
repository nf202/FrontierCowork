FROM coworkbench/r50-office:20261027-amd64
USER root
LABEL org.coworkbench.verifier-context="371bfef68efeb4518c92340eeecc11df1fbbc237c8f53edceb83e5af82df426d"
COPY verifier-payload/371bfef68efeb4518c92340eeecc11df1fbbc237c8f53edceb83e5af82df426d.tar /tmp/verifier.tar
RUN mkdir -p /tests /logs/verifier && tar -xf /tmp/verifier.tar -C /tests && cd /tests && sha256sum --check context.sha256 && chmod +x /tests/test.sh
