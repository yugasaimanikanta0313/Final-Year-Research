# Use official Python 3.11 slim image (more stable with pandas)
FROM python:3.11-slim

# Install system dependencies (minimal, required for building Python packages)
RUN apt-get update && apt-get install -y --no-install-recommends \
        build-essential git curl \
    && rm -rf /var/lib/apt/lists/*

# Set working directory
WORKDIR /app

# Copy only requirements first to leverage Docker cache
COPY requirements-docker.txt ./requirements.txt

# Install Python dependencies
RUN pip install --no-cache-dir -r requirements.txt

# Set PYTHONPATH so your modules are discoverable
ENV PYTHONPATH=/app

# Copy the demo service and supporting files
COPY demo_service.py ./
COPY database.py ./
COPY llama_inference.py ./
COPY sample_input/ ./sample_input/
COPY dataset/ ./dataset/
COPY models/ ./models/
COPY utils/ ./utils/

# Create artifacts directory (optional, for future use)
RUN mkdir -p ./artifacts

# Expose port 8080
EXPOSE 8080

# Environment variables
ENV PORT=8080 \
    ENABLE_LLM_EXPLANATION=false \
    RATE_LIMIT_RPS=10

# Health check
HEALTHCHECK --interval=30s --timeout=3s --start-period=5s --retries=3 \
    CMD curl -f http://localhost:8080/health || exit 1

# Start the FastAPI demo service
CMD ["uvicorn", "demo_service:app", "--host", "0.0.0.0", "--port", "8080"]
