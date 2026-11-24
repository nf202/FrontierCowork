FROM sha256:404101a36665e9db384e856c61e4bced16e5fb8e13ce359394c4c017d4ccca97
USER root
COPY verifier-payload/76e2ba9b26ae2b5ea45850a638f8c42f080fdcb34fe14999aadf89ee39b82e39.tar /tmp/verifier.tar
RUN mkdir -p /tests /logs/verifier && tar -xf /tmp/verifier.tar -C /tests && cd /tests && sha256sum --check context.sha256
