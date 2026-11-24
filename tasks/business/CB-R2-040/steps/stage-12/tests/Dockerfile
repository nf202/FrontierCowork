FROM coworkbench/r50-office:20261027-amd64
USER root
LABEL org.coworkbench.verifier-context="7c6e81c8b550f2b03ceb78f84da0604561435521307ba6fb68811d6b158972ba"
COPY verifier-payload/7c6e81c8b550f2b03ceb78f84da0604561435521307ba6fb68811d6b158972ba.tar /tmp/verifier-payload.tar
RUN mkdir -p /tests && tar -xf /tmp/verifier-payload.tar -C /tests && rm /tmp/verifier-payload.tar && cd /tests && sha256sum --check context.sha256 && chmod +x /tests/test.sh && mkdir -p /logs/verifier
