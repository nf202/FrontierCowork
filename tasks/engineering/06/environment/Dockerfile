FROM cowork-r3-sumo-energyplus:20261029
USER root
ENV HOME=/tmp LANG=C.UTF-8 TZ=UTC PYTHONDONTWRITEBYTECODE=1 SF07_FROZEN_MANIFEST=/public/runtime/frozen_source_manifests/07.json ENERGYPLUS_BIN=/usr/local/bin/energyplus
COPY public /public
RUN mkdir -p /workspace/output && ln -s /public/starter /workspace/starter && chown 65534:65534 /workspace/output && chown -R 0:0 /public && chmod -R u+rwX,go+rX,go-w /public
WORKDIR /workspace
USER 65534:65534
ENTRYPOINT []
CMD ["sleep", "infinity"]
