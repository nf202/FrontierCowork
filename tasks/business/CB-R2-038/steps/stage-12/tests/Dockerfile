FROM coworkbench/r50-office:20261027-amd64
USER root
LABEL org.coworkbench.verifier-context="335e74dcea44715157b721777a9c8ad7ce6a160cd8a5ae65d3b205ccede6b172"
COPY verifier-payload/335e74dcea44715157b721777a9c8ad7ce6a160cd8a5ae65d3b205ccede6b172.tar /tmp/verifier-payload.tar
RUN mkdir -p /tests && tar -xf /tmp/verifier-payload.tar -C /tests && rm /tmp/verifier-payload.tar && cd /tests && sha256sum --check context.sha256 && chmod +x /tests/test.sh && mkdir -p /logs/verifier
