FROM sha256:404101a36665e9db384e856c61e4bced16e5fb8e13ce359394c4c017d4ccca97
USER root
COPY verifier-payload/7a3d9e9aa098e6f25d23021204efb5a3f224fa4eddc7334c360587bfe445d9ef.tar /tmp/verifier.tar
RUN mkdir -p /tests /logs/verifier && tar -xf /tmp/verifier.tar -C /tests && cd /tests && sha256sum --check context.sha256
