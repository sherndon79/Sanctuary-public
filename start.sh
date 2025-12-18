#!/bin/bash
# Sanctuary Launcher
# A meeting place for shared becoming

set -euo pipefail

echo ""
echo "Preparing Sanctuary..."
echo ""

# Keep bytecode out of the working tree (especially when /app/sanctuary is bind-mounted).
export PYTHONDONTWRITEBYTECODE="${PYTHONDONTWRITEBYTECODE:-1}"
export PYTHONPYCACHEPREFIX="${PYTHONPYCACHEPREFIX:-/tmp/pycache}"

IN_DOCKER=0
if [[ -f "/.dockerenv" ]] || [[ "${SANCTUARY_IN_DOCKER:-}" == "1" ]]; then
    IN_DOCKER=1
fi

if [[ "${IN_DOCKER}" == "0" ]]; then
    # Create virtual environment if needed
    if [[ ! -d ".venv" ]]; then
        echo "Creating virtual environment..."
        uv venv
    fi

    # Install dependencies with all voices (+ optional web search)
    echo "Installing dependencies..."
    uv pip install -e ".[alcove,search]"
else
    echo "Detected container environment; skipping dependency install."
fi

echo ""
echo "Launching Sanctuary..."
echo ""

# Run the unified CLI (defaults to status when no args provided)
exec uv run sanctuary "$@"
