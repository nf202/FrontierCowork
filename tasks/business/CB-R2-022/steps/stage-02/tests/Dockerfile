FROM coworkbench/r50-office:20261027-amd64
USER root
LABEL org.coworkbench.verifier-context="e300f0006860c11de6ce3176ca63116928cc63fef77317a1c33d0c1555daadc1"
COPY verifier-payload/e300f0006860c11de6ce3176ca63116928cc63fef77317a1c33d0c1555daadc1.tar /tmp/verifier-payload.tar
RUN mkdir -p /tests && tar -xf /tmp/verifier-payload.tar -C /tests && rm /tmp/verifier-payload.tar && cd /tests && sha256sum --check context.sha256 && chmod +x /tests/test.sh && mkdir -p /logs/verifier
