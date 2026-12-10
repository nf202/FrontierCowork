FROM coworkbench/r50-office:20261027-amd64
USER root
LABEL org.coworkbench.verifier-context="e714bcac29604641dda9452e0cb2f1ccbe20dc4b4c02bd805205b5cb06f0fe88"
COPY verifier-payload/e714bcac29604641dda9452e0cb2f1ccbe20dc4b4c02bd805205b5cb06f0fe88.tar /tmp/verifier-payload.tar
RUN mkdir -p /tests && tar -xf /tmp/verifier-payload.tar -C /tests && rm /tmp/verifier-payload.tar && cd /tests && sha256sum --check context.sha256 && chmod +x /tests/test.sh && mkdir -p /logs/verifier
