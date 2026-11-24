FROM public.ecr.aws/docker/library/python:3.12-slim-bookworm@sha256:34386ef0cb081344d7ec1c103ba398e6e9f64e9ab3a1509accc92a4e24a07258
WORKDIR /workspace
COPY client/client.py /opt/cowork/client.py
COPY client/cowork /usr/local/bin/cowork
RUN chmod 755 /usr/local/bin/cowork && mkdir -p /logs/verifier
CMD ["sleep", "infinity"]
