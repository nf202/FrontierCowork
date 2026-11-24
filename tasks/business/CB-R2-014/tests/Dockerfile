FROM coworkbench/r50-office:20261027-amd64
USER root
LABEL org.coworkbench.verifier-context="a99e36ffc60426ee91fe91d61b52204c376e6072004a452a03ff1d0655ca57cd"
COPY verifier-payload/a99e36ffc60426ee91fe91d61b52204c376e6072004a452a03ff1d0655ca57cd.tar /tmp/verifier-payload.tar
RUN mkdir -p /tests && tar -xf /tmp/verifier-payload.tar -C /tests && rm /tmp/verifier-payload.tar && cd /tests && sha256sum --check context.sha256 && chmod +x /tests/test.sh && mkdir -p /logs/verifier
