# syntax=docker/dockerfile:1

# ---- Base image -----------------------------------------------------------
# Use a slim, pinned Python base image for small size and reproducible builds.
FROM python:3.12-slim AS runtime

# Prevent Python from writing .pyc files and force stdout/stderr to be
# unbuffered so logs show up immediately in `kubectl logs`.
ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PORT=8000

# Create a dedicated, unprivileged user to run the application (never root).
RUN groupadd --system appgroup \
    && useradd --system --gid appgroup --no-create-home appuser

WORKDIR /app

# Install dependencies first to leverage Docker layer caching.
COPY requirements.txt .
RUN pip install --no-cache-dir --upgrade pip \
    && pip install --no-cache-dir -r requirements.txt

# Copy application source.
COPY app.py .

# Drop privileges.
USER appuser

# The container listens on 8000 (matches gunicorn bind below).
EXPOSE 8000

# Serve with gunicorn (production WSGI server), not the Flask dev server.
# 2 workers x 4 threads is a sane default for a small service; tune as needed.
CMD ["gunicorn", "--bind", "0.0.0.0:8000", "--workers", "2", "--threads", "4", "--timeout", "60", "app:app"]
