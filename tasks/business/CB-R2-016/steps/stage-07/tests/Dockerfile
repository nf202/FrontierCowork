FROM coworkbench/r50-office:20261027-amd64
USER root
LABEL org.coworkbench.verifier-context="0af1abd1d1c62b6fbc7f12e5908f4d41f9f494f8bb18cc19a892134f9bed9432"
COPY verifier-payload/0af1abd1d1c62b6fbc7f12e5908f4d41f9f494f8bb18cc19a892134f9bed9432.tar /tmp/verifier-payload.tar
RUN mkdir -p /tests && tar -xf /tmp/verifier-payload.tar -C /tests && rm /tmp/verifier-payload.tar && cd /tests && sha256sum --check context.sha256 && chmod +x /tests/test.sh && mkdir -p /logs/verifier
