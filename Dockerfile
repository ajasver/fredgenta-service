# Fredgenta Cloud Service - Docker Configuration
# Agent 007's tactical deployment container for Google Cloud TPU operations
# Mission: Deploy high-performance audio generation service with military precision

# Use Python 3.11 slim base image for optimal performance
FROM python:3.11-slim

# Set environment variables for production deployment
ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1 \
    PIP_DISABLE_PIP_VERSION_CHECK=1

# Set working directory
WORKDIR /app

# Install system dependencies for audio processing
RUN apt-get update && apt-get install -y \
    # Audio libraries
    libsndfile1-dev \
    libsox-dev \
    ffmpeg \
    # Build tools
    gcc \
    g++ \
    make \
    # System utilities
    curl \
    wget \
    && rm -rf /var/lib/apt/lists/*

# Create non-root user for security
RUN groupadd -r appuser && useradd -r -g appuser appuser

# Copy requirements first for better caching
COPY requirements.txt .

# Install Python dependencies
RUN pip install --no-cache-dir -r requirements.txt

# Copy application code
COPY . .

# Create necessary directories
RUN mkdir -p /app/logs /app/models /app/cache && \
    chown -R appuser:appuser /app

# Switch to non-root user
USER appuser

# Expose the service port
EXPOSE 8000

# Health check endpoint
HEALTHCHECK --interval=30s --timeout=30s --start-period=60s --retries=3 \
    CMD curl -f http://localhost:8000/api/v1/health || exit 1

# Production startup command
CMD ["uvicorn", "main:app", "--host", "0.0.0.0", "--port", "8000", "--workers", "1"]