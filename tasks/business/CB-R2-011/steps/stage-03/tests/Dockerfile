FROM coworkbench/r50-office:20261027-amd64
USER root
LABEL org.coworkbench.verifier-context="75ca44132082ed6e5c6100d992ec2d24adf3c275c09d57839ee77d998427cabd"
COPY verifier-payload/75ca44132082ed6e5c6100d992ec2d24adf3c275c09d57839ee77d998427cabd.tar /tmp/verifier-payload.tar
RUN mkdir -p /tests && tar -xf /tmp/verifier-payload.tar -C /tests && rm /tmp/verifier-payload.tar && cd /tests && sha256sum --check context.sha256 && chmod +x /tests/test.sh && mkdir -p /logs/verifier
