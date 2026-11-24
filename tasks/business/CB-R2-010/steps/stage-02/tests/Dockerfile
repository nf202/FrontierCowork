FROM coworkbench/r50-office:20261027-amd64
USER root
LABEL org.coworkbench.verifier-context="d8f9804342df572eb48a06e9d0fcd3aaa33c4b5a7f99e7ed18a1dba6763d97ed"
COPY verifier-payload/d8f9804342df572eb48a06e9d0fcd3aaa33c4b5a7f99e7ed18a1dba6763d97ed.tar /tmp/verifier-payload.tar
RUN mkdir -p /tests && tar -xf /tmp/verifier-payload.tar -C /tests && rm /tmp/verifier-payload.tar && cd /tests && sha256sum --check context.sha256 && chmod +x /tests/test.sh && mkdir -p /logs/verifier
