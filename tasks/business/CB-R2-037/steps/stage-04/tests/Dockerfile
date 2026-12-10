FROM coworkbench/r50-office:20261027-amd64
USER root
COPY verifier-payload/9a3ab4ae8d5782dcfcff2ef36636b8e3cb5b61a8168355d11be9b9139f81724c.tar /payload.tar
RUN mkdir -p /tests /logs/verifier && tar -xf /payload.tar -C /tests && cd /tests && sha256sum --check context.sha256
RUN cp /tests/native_calc_capture.py /native_calc_capture.py
RUN echo "eb83c7418918eddcf7792527f8d23ed9d14ece09dec1f14675e217b624e5670c  /opt/r50-office/native_calc.py" | sha256sum --check - && cp /opt/r50-office/native_calc.py /opt/r50-office/native_calc.original-hash-contract.py && cp /native_calc_capture.py /opt/r50-office/native_calc.py
