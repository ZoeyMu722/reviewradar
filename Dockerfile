FROM ubuntu:latest
LABEL authors="liping"

ENTRYPOINT ["top", "-b"]


FROM python:3.12-slim-bookworm

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1 \
    OMP_NUM_THREADS=2 \
    MKL_NUM_THREADS=2 \
    RAG_THREADS=2 \
    HF_HOME=/app/.cache/huggingface

WORKDIR /app

# Required Linux runtime libraries
RUN apt-get update \
    && apt-get install -y --no-install-recommends \
       libgomp1 \
       ca-certificates \
    && rm -rf /var/lib/apt/lists/*

# Install CPU-only PyTorch
RUN pip install \
    --index-url https://download.pytorch.org/whl/cpu \
    torch==2.2.2

# Install application dependencies
COPY requirements-prod.txt .

RUN pip install -r requirements-prod.txt \
    && pip check

# Copy application source
COPY . .

# Run as a non-root user
RUN useradd --create-home --uid 10001 appuser \
    && mkdir -p /app/data \
                /app/.cache/huggingface \
                /app/.reviewradar-cache \
    && chown -R appuser:appuser /app

USER appuser

EXPOSE 8000

HEALTHCHECK --interval=30s \
    --timeout=5s \
    --start-period=60s \
    --retries=3 \
    CMD python -c "import urllib.request; urllib.request.urlopen('http://127.0.0.1:8000/api/health', timeout=3)"

CMD ["python", "-m", "uvicorn", \
     "backend.main:app", \
     "--host", "0.0.0.0", \
     "--port", "8000", \
     "--workers", "1"]
