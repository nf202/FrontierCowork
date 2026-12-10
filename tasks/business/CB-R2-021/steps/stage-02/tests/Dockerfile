FROM coworkbench/r50-office:20261027-amd64
USER root
LABEL org.coworkbench.verifier-context="3fed5c8116099c5ae483adf0032337c08faacfdc813f569f2d1dbfb3b548a680"
COPY verifier-payload/3fed5c8116099c5ae483adf0032337c08faacfdc813f569f2d1dbfb3b548a680.tar /tmp/verifier-payload.tar
RUN mkdir -p /tests && tar -xf /tmp/verifier-payload.tar -C /tests && rm /tmp/verifier-payload.tar && cd /tests && sha256sum --check context.sha256 && chmod +x /tests/test.sh && mkdir -p /logs/verifier
