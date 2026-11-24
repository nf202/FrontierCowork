FROM coworkbench/r50-office:20261027-amd64
USER root
LABEL org.coworkbench.verifier-context="714a5307a179456ec0cb3d8c553021401b1a7c21ec016a631b96de66d9e69feb"
COPY verifier-payload/714a5307a179456ec0cb3d8c553021401b1a7c21ec016a631b96de66d9e69feb.tar /tmp/verifier-payload.tar
RUN mkdir -p /tests && tar -xf /tmp/verifier-payload.tar -C /tests && rm /tmp/verifier-payload.tar && cd /tests && sha256sum --check context.sha256 && chmod +x /tests/test.sh && mkdir -p /logs/verifier
