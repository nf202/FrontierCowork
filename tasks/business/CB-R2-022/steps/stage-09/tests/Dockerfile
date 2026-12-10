FROM coworkbench/r50-office:20261027-amd64
USER root
LABEL org.coworkbench.verifier-context="11a7ee62209f7b7b3daa86fc68d178e170489b56dc319575eb64bb8a65eeeaa0"
COPY verifier-payload/11a7ee62209f7b7b3daa86fc68d178e170489b56dc319575eb64bb8a65eeeaa0.tar /tmp/verifier-payload.tar
RUN mkdir -p /tests && tar -xf /tmp/verifier-payload.tar -C /tests && rm /tmp/verifier-payload.tar && cd /tests && sha256sum --check context.sha256 && chmod +x /tests/test.sh && mkdir -p /logs/verifier
