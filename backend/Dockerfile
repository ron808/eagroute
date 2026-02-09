# =============================================================================
# DOCKERFILE - EagRoute Backend
# =============================================================================
# This file tells Docker how to build our Python backend container.
#
# Build process:
#   1. Start with official Python image
#   2. Install system dependencies
#   3. Install Python packages
#   4. Copy our application code
#   5. Run the FastAPI server
# =============================================================================

# Use Python 3.11 slim image (smaller than full image)
FROM python:3.11-slim

# Set environment variables
# PYTHONDONTWRITEBYTECODE: Prevents Python from creating .pyc files
# PYTHONUNBUFFERED: Ensures our print statements appear in Docker logs
ENV PYTHONDONTWRITEBYTECODE=1
ENV PYTHONUNBUFFERED=1

# Set the working directory inside the container
# All subsequent commands run from this directory
WORKDIR /app

# Install system dependencies needed for psycopg2 (PostgreSQL driver)
# We clean up apt cache after to keep image small
RUN apt-get update && apt-get install -y \
    gcc \
    libpq-dev \
    && rm -rf /var/lib/apt/lists/*

# Copy requirements first (Docker caches this layer)
# If requirements.txt hasn't changed, Docker won't reinstall packages
COPY requirements.txt .

# Install Python dependencies
# --no-cache-dir: Don't cache pip packages (smaller image)
# --upgrade: Ensure pip itself is up to date
RUN pip install --no-cache-dir --upgrade pip && \
    pip install --no-cache-dir -r requirements.txt

# Copy the rest of our application code
# This happens last because code changes frequently
# and we want to maximize cache usage
COPY . .

# Expose port 8000 (documentation only, doesn't actually publish)
EXPOSE 8000

# Default command to run when container starts
# This can be overridden in docker-compose.yml
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
