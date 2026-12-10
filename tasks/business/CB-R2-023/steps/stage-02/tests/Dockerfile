FROM coworkbench/r50-office:20261027-amd64
USER root
LABEL org.coworkbench.verifier-context="b65d127881847e425a4a3d891f284d2166432e35b39f2725a6c3931621e73ed2"
COPY verifier-payload/b65d127881847e425a4a3d891f284d2166432e35b39f2725a6c3931621e73ed2.tar /tmp/verifier.tar
RUN mkdir -p /tests /logs/verifier && tar -xf /tmp/verifier.tar -C /tests && cd /tests && sha256sum --check context.sha256 && chmod +x /tests/test.sh
