FROM debian:bookworm-slim
ENV DEBIAN_FRONTEND=noninteractive LANG=C.UTF-8 TZ=UTC PYTHONDONTWRITEBYTECODE=1
RUN apt-get update && apt-get install -y --no-install-recommends python3 python3-openpyxl python3-docx python3-pil python3-cairosvg python3-fitz libreoffice-calc libreoffice-writer fonts-dejavu-core sqlite3 ca-certificates python3-venv && rm -rf /var/lib/apt/lists/*
WORKDIR /work
RUN mkdir -p /work/out /logs/agent /logs/verifier
RUN python3 -m venv /opt/pandas15 && python3 -m venv /opt/pandas22
RUN /opt/pandas15/bin/pip install --no-cache-dir numpy==1.26.4 pandas==1.5.3 python-dateutil==2.9.0.post0 pytz==2024.2 six==1.16.0 && /opt/pandas22/bin/pip install --no-cache-dir numpy==1.26.4 pandas==2.2.3 python-dateutil==2.9.0.post0 pytz==2024.2 six==1.16.0 tzdata==2024.2
RUN chmod -R a-w /opt/pandas15 /opt/pandas22
WORKDIR /work
COPY . /tests/
RUN chmod -R go-rwx /tests && mkdir -p /work/out /logs/verifier
