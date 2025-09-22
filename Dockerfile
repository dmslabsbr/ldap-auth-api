# syntax=docker/dockerfile:1

FROM python:3.11-slim AS base

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1

WORKDIR /app

# Create and use a virtual environment inside the image
RUN python -m venv /opt/venv
ENV PATH="/opt/venv/bin:$PATH"

# Install dependencies first (better layer caching)
COPY requirements.txt ./
RUN pip install --upgrade pip && pip install -r requirements.txt

# Copy application code
COPY app ./app
COPY VERSION README.md ./

# OCI labels and version
ARG VERSION=0.0.0
LABEL org.opencontainers.image.title="LDAP Auth API" \
      org.opencontainers.image.version="${VERSION}" \
      org.opencontainers.image.description="FastAPI service to verify LDAP credentials with rate limiting" \
      org.opencontainers.image.licenses="MIT"

EXPOSE 8000

# Default command (can be overridden)
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
