FROM coworkbench/r50-office:20261027-amd64
USER root
LABEL org.coworkbench.verifier-context="9c0b330f9ef0c9cffb122cf30cfe5c8856da6aa359736f3c14b1ba3e4b74aa31"
COPY verifier-payload/9c0b330f9ef0c9cffb122cf30cfe5c8856da6aa359736f3c14b1ba3e4b74aa31.tar /tmp/verifier-payload.tar
RUN mkdir -p /tests && tar -xf /tmp/verifier-payload.tar -C /tests && rm /tmp/verifier-payload.tar && cd /tests && sha256sum --check context.sha256 && chmod +x /tests/test.sh && mkdir -p /logs/verifier
