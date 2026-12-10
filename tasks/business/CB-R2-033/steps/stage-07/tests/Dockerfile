FROM coworkbench/r50-office:20261027-amd64
USER root
LABEL org.coworkbench.verifier-context="c77fb8196fe29096e99d56e2cbb6d9b53ae5f37f63300781837e53066bf57bb4"
COPY verifier-payload/c77fb8196fe29096e99d56e2cbb6d9b53ae5f37f63300781837e53066bf57bb4.tar /tmp/verifier-payload.tar
RUN mkdir -p /tests && tar -xf /tmp/verifier-payload.tar -C /tests && rm /tmp/verifier-payload.tar && cd /tests && sha256sum --check context.sha256 && chmod +x /tests/test.sh && mkdir -p /logs/verifier
