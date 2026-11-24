FROM coworkbench/r50-office:20261027-amd64
USER root
LABEL org.coworkbench.verifier-context="d7e2f7f9a6a65c05e2cc3b76b6a5a4c6f9516d81ae3a837c0b8e060519b54186"
COPY verifier-payload/d7e2f7f9a6a65c05e2cc3b76b6a5a4c6f9516d81ae3a837c0b8e060519b54186.tar /tmp/verifier-payload.tar
RUN mkdir -p /tests && tar -xf /tmp/verifier-payload.tar -C /tests && rm /tmp/verifier-payload.tar && cd /tests && sha256sum --check context.sha256 && chmod +x /tests/test.sh && mkdir -p /logs/verifier
