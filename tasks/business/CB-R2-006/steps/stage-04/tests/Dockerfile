FROM coworkbench/r50-office:20261027-amd64
USER root
LABEL org.coworkbench.verifier-context="a2a40b6e7399444cf27ed3d6ddd8abdc2e2dd3044f7271916ae593231545269b"
COPY verifier-payload/a2a40b6e7399444cf27ed3d6ddd8abdc2e2dd3044f7271916ae593231545269b.tar /tmp/verifier-payload.tar
RUN mkdir -p /tests && tar -xf /tmp/verifier-payload.tar -C /tests && rm /tmp/verifier-payload.tar && cd /tests && sha256sum --check context.sha256 && chmod +x /tests/test.sh && mkdir -p /logs/verifier
