FROM python:3.13-slim

# Install system dependencies (needed for Tantivy and potential C extensions)
RUN apt-get update && apt-get install -y --no-install-recommends \
    build-essential \
    curl \
    && rm -rf /var/lib/apt/lists/*

# Install uv for fast dependency management
COPY --from=ghcr.io/astral-sh/uv:latest /uv /bin/uv
ENV UV_SYSTEM_PYTHON=1

WORKDIR /app

# Copy dependency files
COPY pyproject.toml requirements.txt ./

# Install dependencies using uv
RUN uv pip install -r requirements.txt

# Copy source code
COPY . .

# Set PYTHONPATH to include backend so python can resolve modules
ENV PYTHONPATH=/app/backend

# The command is overridden by docker-compose for backend vs frontend
CMD ["bash"]
