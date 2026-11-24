FROM coworkbench/r50-office:20261027-amd64
USER root
LABEL org.coworkbench.verifier-context="0355b7cb08c2c74f582d6d35d99a73450baedae20ddb424eae8bdc2117a758bb"
COPY verifier-payload/0355b7cb08c2c74f582d6d35d99a73450baedae20ddb424eae8bdc2117a758bb.tar /tmp/verifier-payload.tar
RUN mkdir -p /tests && tar -xf /tmp/verifier-payload.tar -C /tests && rm /tmp/verifier-payload.tar && cd /tests && sha256sum --check context.sha256 && chmod +x /tests/test.sh && mkdir -p /logs/verifier
