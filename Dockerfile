FROM python:3.13-alpine

WORKDIR /app
COPY service/requirements.txt /app/requirements.txt
RUN pip install --no-cache-dir -r /app/requirements.txt
COPY service/server.py /app/server.py

EXPOSE 8097
HEALTHCHECK --interval=15s --timeout=5s --retries=5 --start-period=10s \
  CMD wget -qO- http://127.0.0.1:8097/api/nextsupport/health >/dev/null || exit 1

CMD ["python", "/app/server.py"]

LABEL org.opencontainers.image.source="https://github.com/human-centered-computing/nextsupport" \
      org.nextlife.source.kind="independent-product"
