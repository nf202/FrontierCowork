FROM coworkbench/r50-office:20261027-amd64
USER root
LABEL org.coworkbench.verifier-context="bc850ee65c618ec2f4f6d83b1c5520b54f2359f83ae0e6338b7920f50e6907c7"
COPY verifier-payload/bc850ee65c618ec2f4f6d83b1c5520b54f2359f83ae0e6338b7920f50e6907c7.tar /tmp/verifier-payload.tar
RUN mkdir -p /tests && tar -xf /tmp/verifier-payload.tar -C /tests && rm /tmp/verifier-payload.tar && cd /tests && sha256sum --check context.sha256 && chmod +x /tests/test.sh && mkdir -p /logs/verifier
