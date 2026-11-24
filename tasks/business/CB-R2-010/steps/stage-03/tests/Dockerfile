FROM coworkbench/r50-office:20261027-amd64
USER root
LABEL org.coworkbench.verifier-context="dcad3eb06ce884b79d6a1da2b775a3919c8a9dcb673ddd4e39ca43058da6769c"
COPY verifier-payload/dcad3eb06ce884b79d6a1da2b775a3919c8a9dcb673ddd4e39ca43058da6769c.tar /tmp/verifier-payload.tar
RUN mkdir -p /tests && tar -xf /tmp/verifier-payload.tar -C /tests && rm /tmp/verifier-payload.tar && cd /tests && sha256sum --check context.sha256 && chmod +x /tests/test.sh && mkdir -p /logs/verifier
