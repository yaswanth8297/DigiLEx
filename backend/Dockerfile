FROM python:3.11-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1 \
    OMP_THREAD_LIMIT=1 \
    PORT=8000

# Install Tesseract OCR with English, Telugu, Hindi, and Sanskrit language data
RUN apt-get update && apt-get install -y --no-install-recommends \
    tesseract-ocr \
    tesseract-ocr-eng \
    tesseract-ocr-tel \
    tesseract-ocr-hin \
    tesseract-ocr-san \
    curl \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /app

COPY requirements.txt .
RUN pip install --upgrade pip && pip install -r requirements.txt

COPY alembic.ini .
COPY alembic ./alembic
COPY app ./app
COPY data ./data
COPY scripts ./scripts
COPY start.sh ./start.sh

# Normalize LF endings just in case built from Windows checkout and drop root privileges
RUN sed -i 's/\r$//' ./start.sh \
    && chmod +x ./start.sh \
    && useradd --create-home --shell /bin/sh digilex \
    && mkdir -p /app/storage \
    && chown -R digilex:digilex /app

USER digilex

EXPOSE 8000

HEALTHCHECK --interval=30s --timeout=5s --start-period=20s --retries=3 \
    CMD curl -fsS "http://localhost:${PORT:-8000}/api/v1/health" || exit 1

CMD ["./start.sh"]
