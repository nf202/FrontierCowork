ARG MAIN_IMAGE
FROM ${MAIN_IMAGE}
USER root
COPY private/evaluate.py private/check_scene.py /private/
COPY tests /tests
RUN chmod -R a-w /private /tests
WORKDIR /tmp
CMD ["sh","/tests/test.sh"]
