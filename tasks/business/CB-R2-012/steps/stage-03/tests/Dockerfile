FROM coworkbench/r50-office:20261027-amd64
USER root
LABEL org.coworkbench.verifier-context="a12c30a70363adb3012e338d856fda658c3da35ed3423fd88f23247ec55455ec"
COPY verifier-payload/a12c30a70363adb3012e338d856fda658c3da35ed3423fd88f23247ec55455ec.tar /tmp/verifier-payload.tar
RUN mkdir -p /tests && tar -xf /tmp/verifier-payload.tar -C /tests && rm /tmp/verifier-payload.tar && cd /tests && sha256sum --check context.sha256 && chmod +x /tests/test.sh && mkdir -p /logs/verifier
