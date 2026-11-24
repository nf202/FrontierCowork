FROM coworkbench/r50-office:20261027-amd64
USER root
LABEL org.coworkbench.verifier-context="ac2098da13a7873c8415494644f7ec68501b5e6309b3e8a93c3332317f655c29"
COPY verifier-payload/ac2098da13a7873c8415494644f7ec68501b5e6309b3e8a93c3332317f655c29.tar /tmp/verifier-payload.tar
RUN mkdir -p /tests && tar -xf /tmp/verifier-payload.tar -C /tests && rm /tmp/verifier-payload.tar && cd /tests && sha256sum --check context.sha256 && chmod +x /tests/test.sh && mkdir -p /logs/verifier
