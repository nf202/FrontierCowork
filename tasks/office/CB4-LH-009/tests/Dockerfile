# Explicit direct dependency pins from the validated image. No floating version fallback.
# Repositories may retire versions; then the build must fail, not silently change the baseline.
FROM python:3.12.12-slim-bookworm@sha256:593bd06efe90efa80dc4eee3948be7c0fde4134606dd40d8dd8dbcade98e669c
ADD https://snapshot.debian.org/file/85be8fcf3d5e2c7a62329c40f4d35762f186a8ab /tmp/cowork-ca-certificates.deb
RUN echo '62b08a77d985d4253894b1f69aebda5925034ca4e294add364167fad8cb64a44  /tmp/cowork-ca-certificates.deb' | sha256sum -c - && test "$(dpkg-deb -f /tmp/cowork-ca-certificates.deb Version)" = '20250419~deb12u1'
RUN sed -i s@http://deb.debian.org@https://deb.debian.org@g /etc/apt/sources.list.d/debian.sources && apt-get update && apt-get install -y --no-install-recommends \
  libreoffice-calc=4:7.4.7-1+deb12u14 libreoffice-writer=4:7.4.7-1+deb12u14 libreoffice-impress=4:7.4.7-1+deb12u14 \
  fonts-dejavu-core=2.37-6 fonts-liberation=1:1.07.4-11 fonts-noto-cjk=1:20220127+repack1-1 \
  poppler-utils=22.12.0-2+deb12u3 /tmp/cowork-ca-certificates.deb curl=7.88.1-10+deb12u15 \
  nodejs=18.20.4+dfsg-1~deb12u3 npm=9.2.0~ds1-1 && rm -rf /var/lib/apt/lists/*
RUN pip install --no-cache-dir openpyxl==3.1.5 python-docx==1.2.0 python-pptx==1.0.2 Pillow==11.3.0 lxml==6.0.2 && npm install -g @openai/codex@0.154.0
RUN dpkg-query -W > /opt/office-dpkg.lock && pip freeze > /opt/office-pip.lock
WORKDIR /workspace

RUN apt-get update && office_deb_version="$(dpkg-query -W -f='${Version}' libreoffice-core)" && apt-get install -y --no-install-recommends "python3-uno=${office_deb_version}" && rm -rf /var/lib/apt/lists/* && /usr/bin/python3 -c 'import uno; print("UNO import available")' && dpkg-query -W > /opt/office-uno-dpkg.lock
WORKDIR /workspace
COPY . /tests/
CMD ["sleep","infinity"]
