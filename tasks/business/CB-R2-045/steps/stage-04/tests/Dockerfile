FROM coworkbench/r50-office:20261027-amd64
USER root
COPY verifier-payload/b809c3a9ab4abd17a2920967468a95abc7f7bfbcc2102d7c7e8f92c8302dd579.tar /payload.tar
RUN mkdir -p /tests /logs/verifier && tar -xf /payload.tar -C /tests && cd /tests && sha256sum --check context.sha256 && chmod +x test.sh
RUN echo "eb83c7418918eddcf7792527f8d23ed9d14ece09dec1f14675e217b624e5670c  /opt/r50-office/native_calc.py" | sha256sum --check - && cp /opt/r50-office/native_calc.py /opt/r50-office/native_calc.original-hash-contract.py && cp /tests/native_calc_capture.py /opt/r50-office/native_calc.py
