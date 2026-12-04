FROM python:3.15-alpine@sha256:0f9552bb28711333da16915ec146f5e6bb44a7fdac9ced15dc17c2e0206346dd

WORKDIR /app
COPY service/requirements.txt /app/requirements.txt
RUN pip install --no-cache-dir -r /app/requirements.txt
COPY service/*.py /app/

EXPOSE 8097
HEALTHCHECK --interval=15s --timeout=5s --retries=5 --start-period=10s \
  CMD wget -qO- http://127.0.0.1:8097/api/nextsupport/health >/dev/null || exit 1

CMD ["python", "/app/server.py"]

LABEL org.opencontainers.image.source="https://github.com/human-centered-computing/nextsupport" \
      org.nextlife.source.kind="independent-product"
