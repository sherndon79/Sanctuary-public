FROM nvidia/cuda:13.0.0-cudnn-devel-ubuntu24.04

# Sanctuary: A meeting place for shared becoming
LABEL maintainer="maintainers@sanctuary.invalid"
LABEL description="Codified architecture for shared becoming between human and AI"

# Install system dependencies
RUN apt-get update && apt-get install -y --no-install-recommends \
    python3.12 \
    python3.12-venv \
    python3-pip \
    curl \
    git \
    libcairo2 \
    libcairo2-dev \
    && rm -rf /var/lib/apt/lists/* \
    && ln -s /usr/bin/python3 /usr/bin/python

# Install uv for fast dependency management
RUN curl -LsSf https://astral.sh/uv/install.sh | sh
RUN install -m 0755 /root/.local/bin/uv /usr/local/bin/uv \
    && if [ -f /root/.local/bin/uvx ]; then install -m 0755 /root/.local/bin/uvx /usr/local/bin/uvx; fi
ENV PATH="/root/.local/bin:$PATH"

# Set working directory
WORKDIR /app

# Copy all source files (readme referenced in pyproject.toml)
COPY pyproject.toml .
COPY uv.lock .
COPY start.sh .
COPY docs/ ./docs/
COPY sanctuary/ ./sanctuary/
COPY tests/ ./tests/

# Ensure non-root runtime users can read project metadata.
RUN chmod 0644 pyproject.toml uv.lock

# Create virtual environment and install dependencies with all voices + vision + search (+ dev tools for tests)
RUN uv venv && uv pip install -e ".[alcove,vision,search,dev]"

# Make start script executable
RUN chmod +x start.sh

# Allow the default non-root runtime user (UID/GID 1000) to reuse the prebuilt venv
# when Compose runs with `user: "${SANCTUARY_UID:-1000}:${SANCTUARY_GID:-1000}"`.
RUN chown -R 1000:1000 /app/.venv

# Activate venv by default
ENV PATH="/app/.venv/bin:$PATH"
ENV VIRTUAL_ENV="/app/.venv"
ENV PYTHONDONTWRITEBYTECODE=1
ENV PYTHONPYCACHEPREFIX=/tmp/pycache
ENV UV_FROZEN=1

# Default command
CMD ["./start.sh"]
