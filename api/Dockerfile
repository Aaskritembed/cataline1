FROM python:3.13-slim

WORKDIR /app

# Install system dependencies including curl for healthcheck
RUN apt-get update && apt-get install -y \
    gcc \
    postgresql-client \
    curl \
    && rm -rf /var/lib/apt/lists/*

# Copy requirements
COPY pyproject.toml .
COPY uv.lock .

# Install uv and dependencies with retry and timeout configuration
RUN pip install uv

# Configure uv for better network handling
ENV UV_HTTP_TIMEOUT=300
ENV UV_CONCURRENT_DOWNLOADS=1

# Install dependencies with retry logic
RUN uv sync --frozen --no-install-project || \
    (echo "Retrying package installation..." && sleep 5 && uv sync --frozen --no-install-project) || \
    (echo "Second retry..." && sleep 10 && uv sync --frozen --no-install-project)

# Copy source code
COPY . .

# Expose port
EXPOSE 8000

# Run the application
CMD ["uv", "run", "uvicorn", "main:app", "--host", "0.0.0.0", "--port", "8000"]
