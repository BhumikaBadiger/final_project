# ════════════════════════════════════════════════════════════════════════════════
#  STAGE 1: Builder
# ════════════════════════════════════════════════════════════════════════════════
FROM python:3.11-slim as builder

WORKDIR /app

# Install build dependencies
RUN apt-get update && apt-get install -y --no-install-recommends \
    gcc \
    g++ \
    && rm -rf /var/lib/apt/lists/*

# Copy requirements
COPY requirements.txt .

# Create virtual environment
RUN python -m venv /opt/venv
ENV PATH="/opt/venv/bin:$PATH"
RUN pip install --upgrade pip && pip install -r requirements.txt

# ════════════════════════════════════════════════════════════════════════════════
#  STAGE 2: Runtime (minimal, production-ready)
# ════════════════════════════════════════════════════════════════════════════════
FROM python:3.11-slim

WORKDIR /app

# Install runtime dependencies only (no build tools)
RUN apt-get update && apt-get install -y --no-install-recommends \
    ca-certificates \
    curl \
    && rm -rf /var/lib/apt/lists/*

# Copy virtual environment from builder
COPY --from=builder /opt/venv /opt/venv

# Set environment variables
ENV PATH="/opt/venv/bin:$PATH" \
    PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1 \
    BKITE_MODE=production

# Copy application code
COPY algo/ ./algo/
COPY api/ ./api/
COPY key.py .
COPY stg1.cfg .
COPY stg2_cfg.py ./algo/

# Create necessary directories
RUN mkdir -p /app/logs /app/data /app/outputs

# Health check
HEALTHCHECK --interval=30s --timeout=10s --start-period=40s --retries=3 \
    CMD curl -f http://localhost:5000/health || exit 1

# Run Flask backend API
EXPOSE 5000

CMD ["python", "-m", "api.algo_service"]
