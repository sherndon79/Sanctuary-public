# Troubleshooting

## “No voices are configured”

- Confirm `.env` exists and is mounted/loaded.
- Required keys:
  - `ANTHROPIC_API_KEY` (Claude / Hearth)
  - `GEMINI_API_KEY` (Gemini / Lintel)
  - `OPENAI_API_KEY` (GPT / Mirror)

## Render/export says “No memories with embeddings”

- `render` and `export` rely on memories that include embeddings.
- Run a trialogue; Sanctuary will record the session to memory.
- Embeddings are only created if the voices agree to embed the session.
- Ensure the vision stack is installed:
  - Local: `uv pip install -e ".[vision]"`
  - Docker image: includes `.[vision]` by default

## “Embeddings stack missing (sentence-transformers/torch)”

- Install optional deps: `uv pip install -e ".[vision]"`

## Docker GPU issues

- If CUDA/GPU is unavailable, you can still run dialogue; rendering may fall back to CPU or fail depending on installed stack.
- Confirm NVIDIA Container Toolkit is installed and the Docker runtime can see the GPU.
