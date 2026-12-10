FROM coworkbench/r50-office:20261027-amd64
USER root
COPY verifier-payload/0bb7c8644878088535f0d6b6a897037888ab902d4bf42857d32c0a7de9427047.tar /payload.tar
RUN mkdir -p /tests /logs/verifier && tar -xf /payload.tar -C /tests && cd /tests && sha256sum --check context.sha256
RUN cp /tests/native_calc_capture.py /native_calc_capture.py
RUN echo "eb83c7418918eddcf7792527f8d23ed9d14ece09dec1f14675e217b624e5670c  /opt/r50-office/native_calc.py" | sha256sum --check - && cp /opt/r50-office/native_calc.py /opt/r50-office/native_calc.original-hash-contract.py && cp /native_calc_capture.py /opt/r50-office/native_calc.py
