# Image for the project API.
FROM python:3.12-slim

# Don't write .pyc files; print logs straight away (no buffering).
ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1

# Small cloud containers report the host's CPU count, not their real share.
# One thread stops numeric libraries starting many threads that fight over a tiny CPU.
ENV OMP_NUM_THREADS=1 \
    LOKY_MAX_CPU_COUNT=1

WORKDIR /app

# Install runtime packages first, so this layer is cached until requirements.txt changes.
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Unprivileged user that owns /app and runs the server.
RUN useradd --create-home --uid 1000 appuser \
    && chown appuser:appuser /app

# The embedding model, at a pinned version and checked by SHA-256. It rarely changes,
# so it is downloaded before the code is copied and stays cached.
COPY scripts/download_model.py scripts/download_model.py
RUN python scripts/download_model.py && chown -R appuser:appuser models

COPY --chown=appuser:appuser configs/ configs/
COPY --chown=appuser:appuser src/ src/
COPY --chown=appuser:appuser rules/ rules/
COPY --chown=appuser:appuser corpus/ corpus/
USER appuser

# Cloud platforms set PORT; 8000 is the default for running locally.
ENV PORT=8000
EXPOSE 8000
CMD ["sh", "-c", "exec uvicorn src.api:app --host 0.0.0.0 --port ${PORT}"]
