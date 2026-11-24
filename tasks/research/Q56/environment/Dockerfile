FROM debian:bookworm-slim
ENV DEBIAN_FRONTEND=noninteractive LANG=C.UTF-8 TZ=UTC PYTHONDONTWRITEBYTECODE=1
RUN apt-get update && apt-get install -y --no-install-recommends python3 python3-openpyxl python3-docx python3-pil python3-cairosvg python3-fitz libreoffice-calc libreoffice-writer fonts-dejavu-core sqlite3 ca-certificates python3-venv && rm -rf /var/lib/apt/lists/*
WORKDIR /work
RUN mkdir -p /work/out /logs/agent /logs/verifier
RUN python3 -m venv /opt/pandas15 && python3 -m venv /opt/pandas22
RUN /opt/pandas15/bin/pip install --no-cache-dir numpy==1.26.4 pandas==1.5.3 python-dateutil==2.9.0.post0 pytz==2024.2 six==1.16.0 && /opt/pandas22/bin/pip install --no-cache-dir numpy==1.26.4 pandas==2.2.3 python-dateutil==2.9.0.post0 pytz==2024.2 six==1.16.0 tzdata==2024.2
RUN chmod -R a-w /opt/pandas15 /opt/pandas22

# Harbor Runner OfflineCodex 0.164.0 requires its matching Code Mode host.
ADD https://registry.npmjs.org/@openai/codex/-/codex-0.164.0-linux-x64.tgz /tmp/cowork-codex-host.tgz
RUN echo '62659fefd9a8efa21a496402fde3c11c025bbeee735a582968f8ffd14cb5f79c  /tmp/cowork-codex-host.tgz' | sha256sum -c - && mkdir -p /tmp/cowork-codex-helper /usr/local/lib/node_modules/@openai/codex/bin && tar -xzf /tmp/cowork-codex-host.tgz --strip-components=4 -C /tmp/cowork-codex-helper package/vendor/x86_64-unknown-linux-musl/bin/codex-code-mode-host && install -m 0755 /tmp/cowork-codex-helper/codex-code-mode-host /usr/local/lib/node_modules/@openai/codex/bin/codex-code-mode-host && echo '8ee4f472e92ac226a189e98998633b2d07f989f208515750764db660369f2926  /usr/local/lib/node_modules/@openai/codex/bin/codex-code-mode-host' | sha256sum -c - && rm -rf /tmp/cowork-codex-host.tgz /tmp/cowork-codex-helper
WORKDIR /work
COPY public/ /work/public/
RUN mkdir -p /work/out /work/inbox /logs/agent /logs/verifier
