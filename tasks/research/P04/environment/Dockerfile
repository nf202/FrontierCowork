# Build context: environment/ ONLY. Runtime must attest clean base layers and mounts.
FROM debian:bookworm-slim
ENV DEBIAN_FRONTEND=noninteractive LANG=C.UTF-8 TZ=UTC PYTHONDONTWRITEBYTECODE=1
RUN apt-get update && apt-get install -y --no-install-recommends python3 python3-openpyxl python3-docx python3-pil python3-cairosvg python3-fitz libreoffice-calc libreoffice-writer fonts-dejavu-core sqlite3 ca-certificates python3-venv && rm -rf /var/lib/apt/lists/*
WORKDIR /work
RUN mkdir -p /work/out /logs/agent /logs/verifier
RUN python3 -m venv /opt/pandas15 && python3 -m venv /opt/pandas22
RUN /opt/pandas15/bin/pip install --no-cache-dir numpy==1.26.4 pandas==1.5.3 python-dateutil==2.9.0.post0 pytz==2024.2 six==1.16.0 && /opt/pandas22/bin/pip install --no-cache-dir numpy==1.26.4 pandas==2.2.3 python-dateutil==2.9.0.post0 pytz==2024.2 six==1.16.0 tzdata==2024.2
RUN chmod -R a-w /opt/pandas15 /opt/pandas22

RUN python3 -m venv /opt/sqlalchemy14 && /opt/sqlalchemy14/bin/pip install --no-cache-dir SQLAlchemy==1.4.54 greenlet==3.1.1 && python3 -m venv /opt/sqlalchemy20 && /opt/sqlalchemy20/bin/pip install --no-cache-dir SQLAlchemy==2.0.36 greenlet==3.1.1 typing_extensions==4.12.2
RUN python3 -m venv /opt/shapely18 && /opt/shapely18/bin/pip install --no-cache-dir shapely==1.8.5.post1 numpy==1.26.4 pyshp==2.3.1 && python3 -m venv /opt/shapely20 && /opt/shapely20/bin/pip install --no-cache-dir shapely==2.0.6 numpy==1.26.4 pyshp==2.3.1
RUN python3 -m venv /opt/numpy21 && /opt/numpy21/bin/pip install --no-cache-dir numpy==2.1.3 && chmod -R a-w /opt
ENV LANG=C.UTF-8 LC_ALL=C.UTF-8 TZ=UTC PYTHONDONTWRITEBYTECODE=1
WORKDIR /work
RUN apt-get update && apt-get install -y --no-install-recommends fonts-noto-cjk=1:20220127+repack1-1 && rm -rf /var/lib/apt/lists/* && fc-cache -f
RUN apt-get update && apt-get install -y --no-install-recommends python3-uno=4:7.4.7-1+deb12u14 && rm -rf /var/lib/apt/lists/*
RUN /usr/bin/python3 -c 'import uno; print("UNO ready")'

USER root
RUN apt-get update && apt-get install -y --no-install-recommends nodejs npm && rm -rf /var/lib/apt/lists/* && npm install -g @openai/codex@0.163.0 && codex --version
RUN /usr/bin/python3 -c "import PIL,docx,openpyxl,lxml; print('research dependencies ok')" && libreoffice --version
RUN python3 -m venv /tmp/pypdf-installer && /tmp/pypdf-installer/bin/pip download --no-deps pypdf==6.13.2 -d /tmp/bench-wheels && /usr/bin/python3 -c "import glob,zipfile,site; [zipfile.ZipFile(p).extractall(site.getsitepackages()[0]) for p in glob.glob('/tmp/bench-wheels/*.whl')]" && rm -rf /tmp/pypdf-installer && ln -sf /usr/bin/python3 /usr/local/bin/python && /usr/bin/python3 -c "import pypdf; print(pypdf.__version__)"
ENV LANG=C.UTF-8 LC_ALL=C.UTF-8
WORKDIR /work

# Harbor Runner OfflineCodex 0.164.0 requires its matching Code Mode host.
ADD https://registry.npmjs.org/@openai/codex/-/codex-0.164.0-linux-x64.tgz /tmp/cowork-codex-host.tgz
RUN echo '62659fefd9a8efa21a496402fde3c11c025bbeee735a582968f8ffd14cb5f79c  /tmp/cowork-codex-host.tgz' | sha256sum -c - && mkdir -p /tmp/cowork-codex-helper /usr/local/lib/node_modules/@openai/codex/bin && tar -xzf /tmp/cowork-codex-host.tgz --strip-components=4 -C /tmp/cowork-codex-helper package/vendor/x86_64-unknown-linux-musl/bin/codex-code-mode-host && install -m 0755 /tmp/cowork-codex-helper/codex-code-mode-host /usr/local/lib/node_modules/@openai/codex/bin/codex-code-mode-host && echo '8ee4f472e92ac226a189e98998633b2d07f989f208515750764db660369f2926  /usr/local/lib/node_modules/@openai/codex/bin/codex-code-mode-host' | sha256sum -c - && rm -rf /tmp/cowork-codex-host.tgz /tmp/cowork-codex-helper
USER root
WORKDIR /work
RUN id research >/dev/null 2>&1 || useradd --create-home --uid 1000 --shell /bin/bash research
COPY public/ /work/
RUN mkdir -p /work/out /work/scratch /work/collected /work/inbox /logs/agent /logs/verifier && chown research:research /work/out /work/scratch && chown -R root:root /work/input /work/collected /work/inbox && chmod -R a-w /work/input && chmod 755 /work/collected /work/inbox && chown research:research /work/collected  # r2 adapter: non-root step setup writes draft history/receipt
RUN chmod -R a+rX /work/input && find /work -maxdepth 1 -type f -exec chmod a+r {} +  # r2-fix4 20261120: platform image kept 0600 modes from the package; make public inputs and /work/*.md (AGENTS.md, common_rules.md) readable by the non-root agent user (no write bits added)
USER research
