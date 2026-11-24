FROM cowork-r3-06:20261029
USER root
COPY . /tests/
RUN chown -R 0:0 /tests && chmod -R go-rwx /tests && mkdir -p /logs/verifier && chmod 0700 /logs/verifier
WORKDIR /workspace
ENTRYPOINT []
CMD ["sleep", "infinity"]
