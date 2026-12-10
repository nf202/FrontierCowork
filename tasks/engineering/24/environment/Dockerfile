# Audited app-only ancestor sha256:59328d3e2d71c87e2966d75402193fa2e8d9b6a7263c59e5f49ce513eb0380c9.
# History contains only Debian/Blender/apt tool layers, no task COPY or assets.
# Import the release image archive before building; no registry pull is needed.
FROM cowork-offline:59328d3e2d71c87e2966d754
ENV LANG=C.UTF-8 LC_ALL=C.UTF-8 FOAM_ETC=/usr/share/openfoam/etc WM_PROJECT_DIR=/usr/share/openfoam OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1
COPY public /task
RUN mkdir -p /workspace /home/engineer && chmod -R a-w /task && chown -R 60000:60000 /workspace /home/engineer
ENV HOME=/home/engineer
WORKDIR /workspace
USER 60000:60000
ENTRYPOINT []
CMD ["sleep","infinity"]
