FROM coworkbench/r50-office:20261027-amd64
USER root
COPY solver-payload/2f3496f04e960f6337f7d3ef55a6cdf172e68c70fad5ed173d666096452533ef.tar /tmp/initial.tar
RUN mkdir -p /workspace/output && tar -xf /tmp/initial.tar -C /workspace && rm /tmp/initial.tar && cd /workspace && sha256sum --check initial-inputs.sha256 && chown -R 1000:1000 /workspace
WORKDIR /workspace
USER 1000:1000
