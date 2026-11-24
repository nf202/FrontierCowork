FROM --platform=linux/amd64 cowork-task23-known-source:config-fixed-71dc54ab0db34139a7aed654687e49e8
USER root
COPY public /work
COPY harbor_collect.py /operator/capture26_collect.py
RUN chown -R 65534:65534 /work && chmod -R u+rwX,go+rX /work
WORKDIR /work
# Root PID1 allows the post-agent collector to settle every candidate UID safely.
# All solver commands are explicitly user65534 via task.toml.
USER root
