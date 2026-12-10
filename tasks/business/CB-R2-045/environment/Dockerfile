FROM coworkbench/r50-office:20261027-amd64
USER root
COPY native_calc_capture.py /native_calc_capture.py
RUN echo "eb83c7418918eddcf7792527f8d23ed9d14ece09dec1f14675e217b624e5670c  /opt/r50-office/native_calc.py" | sha256sum --check - && cp /opt/r50-office/native_calc.py /opt/r50-office/native_calc.original-hash-contract.py && cp /native_calc_capture.py /opt/r50-office/native_calc.py && mkdir -p /tmp/045-reference-private && chown 1000:1000 /tmp/045-reference-private && chmod 700 /tmp/045-reference-private
ENV R50_CAPTURE_ROOT=/tmp/045-reference-private/native-recalc
RUN mkdir -p /workspace /solution /tests /logs/agent /logs/verifier && chown -R 1000:1000 /workspace /solution /tests /logs
WORKDIR /workspace
USER 1000:1000
