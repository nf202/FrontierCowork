FROM coworkbench/r50-office:20261027-amd64
USER root
COPY verifier-payload/f5b289c9a4cf8e13e27b30844581d142bd2ca0010333e160275cc69fc988e8aa.tar /payload.tar
RUN mkdir -p /tests /logs/verifier && tar -xf /payload.tar -C /tests && cd /tests && sha256sum --check context.sha256 && chmod +x test.sh
RUN echo "eb83c7418918eddcf7792527f8d23ed9d14ece09dec1f14675e217b624e5670c  /opt/r50-office/native_calc.py" | sha256sum --check - && cp /opt/r50-office/native_calc.py /opt/r50-office/native_calc.original-hash-contract.py && cp /tests/native_calc_capture.py /opt/r50-office/native_calc.py
