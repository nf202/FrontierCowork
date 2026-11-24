FROM coworkbench/r50-office:20261027-amd64
USER root
LABEL org.coworkbench.verifier-context="ff82ff8b753f614f8ba7ea641d7ceebe62b097baee6fdbccebaccf361772697e"
COPY verifier-payload/ff82ff8b753f614f8ba7ea641d7ceebe62b097baee6fdbccebaccf361772697e.tar /tmp/verifier-payload.tar
RUN mkdir -p /tests && tar -xf /tmp/verifier-payload.tar -C /tests && rm /tmp/verifier-payload.tar && cd /tests && sha256sum --check context.sha256 && chmod +x /tests/test.sh && mkdir -p /logs/verifier
