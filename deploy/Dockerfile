FROM python:3.12-slim

WORKDIR /app
ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PORT=8200 \
    SF_DATA_DIR=/tmp/neuroforge-data

COPY packages/ /app/packages/
COPY cli/ /app/cli/
COPY visions/ /app/visions/
COPY apps/ /app/apps/
COPY gateway.py /app/gateway.py
COPY verify_bci_factory.py /app/verify_bci_factory.py

RUN useradd -m -u 10001 neuroforge && mkdir -p /tmp/neuroforge-data && chown -R neuroforge:neuroforge /app /tmp/neuroforge-data
USER neuroforge

EXPOSE 8200
HEALTHCHECK --interval=30s --timeout=5s --start-period=10s --retries=3 \
  CMD python -c "import urllib.request; urllib.request.urlopen('http://127.0.0.1:8200/health', timeout=3)" || exit 1

CMD ["python", "gateway.py"]
