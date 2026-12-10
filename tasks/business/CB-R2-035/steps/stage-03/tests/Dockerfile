FROM sha256:404101a36665e9db384e856c61e4bced16e5fb8e13ce359394c4c017d4ccca97
USER root
COPY verifier-payload/6ebeccf558b570537fc697fff10e20e44b47f507cef8717e834de0185eb75bb5.tar /tmp/verifier.tar
RUN mkdir -p /tests /logs/verifier && tar -xf /tmp/verifier.tar -C /tests && cd /tests && sha256sum --check context.sha256
