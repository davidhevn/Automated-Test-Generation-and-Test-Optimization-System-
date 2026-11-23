# syntax=docker/dockerfile:1
FROM python:3.12-slim AS base

# Prevent Python from writing .pyc and buffer stdout/stderr
ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PYTHONPATH=/app

WORKDIR /app

# Install minimal OS dependencies needed for packages
RUN apt-get update && apt-get install -y --no-install-recommends \
    curl \
    git \
    build-essential \
    && rm -rf /var/lib/apt/lists/*

# Install Python requirements
COPY requirements.txt /app/
RUN pip install --no-cache-dir --upgrade pip \
    && pip install --no-cache-dir -r requirements.txt

# Copy source code, specs, and initial configurations
COPY app/ /app/app/
COPY sut_orderbooker/ /app/sut_orderbooker/
COPY specs/ /app/specs/
COPY pyproject.toml /app/

# Fail the build if a runtime dependency prevents the API from importing.
RUN python -c "from app.main import app; assert app is not None"

# Create volume mount point for persisted experiment reports and database
RUN mkdir -p /app/data /app/experiments/reports

ENV DATABASE_URL="sqlite:////app/data/autotestopt.db"
ENV PORT=8000

EXPOSE 8000 8080

# Default entrypoint starts AutoTestOpt Workbench & API on dynamic $PORT (Render/Cloud) or 8000
CMD ["sh", "-c", "uvicorn app.main:app --host 0.0.0.0 --port ${PORT:-8000}"]
