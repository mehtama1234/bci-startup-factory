# Hardened Production Container for NeuroForge OS (Zero PyPI Runtime Dependencies)
FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PORT=8200 \
    SF_DATA_DIR=/data/neuroforge \
    NEUROFORGE_RATE_LIMIT_RPM=600 \
    NEUROFORGE_CORS_ORIGINS=*

RUN useradd --create-home --shell /bin/bash neuroforge \
    && mkdir -p /app /data/neuroforge \
    && chown -R neuroforge:neuroforge /app /data

WORKDIR /app
COPY --chown=neuroforge:neuroforge . /app

USER neuroforge
EXPOSE 8200

HEALTHCHECK --interval=30s --timeout=5s --start-period=10s --retries=3 \
  CMD python -c "import os, urllib.request; urllib.request.urlopen(f'http://127.0.0.1:{os.environ.get(\"PORT\", \"8200\")}/health', timeout=3)" || exit 1

CMD ["python", "gateway.py"]
