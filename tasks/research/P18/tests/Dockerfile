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
WORKDIR /work
COPY . /tests/
RUN mkdir -p /work/out /logs/verifier /work/runtime_tmp && chmod -R go-rwx /tests && chmod 700 /logs/verifier && chmod 1777 /work/runtime_tmp
ENV TMPDIR=/work/runtime_tmp
ENV PYTHONDONTWRITEBYTECODE=1
