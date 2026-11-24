FROM coworkbench/r50-office:20261027-amd64
USER root
LABEL org.coworkbench.verifier-context="e8ca9636bd8d56aa0ef2a424168fa64e039be3797786f6b7f6b772b8748c983a"
COPY verifier-payload/e8ca9636bd8d56aa0ef2a424168fa64e039be3797786f6b7f6b772b8748c983a.tar /tmp/verifier-payload.tar
RUN mkdir -p /tests && tar -xf /tmp/verifier-payload.tar -C /tests && rm /tmp/verifier-payload.tar && cd /tests && sha256sum --check context.sha256 && chmod +x /tests/test.sh && mkdir -p /logs/verifier
