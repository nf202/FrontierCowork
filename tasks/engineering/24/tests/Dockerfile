FROM cowork-offline:e9568462b67057473d0250c4
USER 0:0
# Use the actual shipped empty_sequencer_r1 evaluator, not the older baked entry.
COPY . /tests/
RUN chmod -R go-rwx /tests
WORKDIR /tmp
ENTRYPOINT []
CMD ["sleep", "infinity"]
