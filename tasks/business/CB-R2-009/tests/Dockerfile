FROM coworkbench/r50-office:20261027-amd64
USER root
LABEL org.coworkbench.verifier-context="be5e88c39ebcb5be58f84e49237510c73d806e68087b82b666b9bb7b9776ffc4"
COPY verifier-payload/be5e88c39ebcb5be58f84e49237510c73d806e68087b82b666b9bb7b9776ffc4.tar /tmp/verifier-payload.tar
RUN mkdir -p /tests && tar -xf /tmp/verifier-payload.tar -C /tests && rm /tmp/verifier-payload.tar && cd /tests && sha256sum --check context.sha256 && chmod +x /tests/test.sh && mkdir -p /logs/verifier
