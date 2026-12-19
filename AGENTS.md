# kalon

CLI and Python client for LLMs using LiteLLM with key pooling, rotation, and streaming fallback.

## Commands

- `uv sync` — install dependencies
- `uv run kalon chat "<prompt>"` — stream prompt to LLM (uses default model in `.env` or `--model`)
- `uv run pytest` — run unit tests (isolated from local `.env`)
- `uv run ruff check .` — lint
- `uv run ruff format .` — format

## Architecture

- `src/kalon/router.py` — `litellm.Router` setup, key-pool extraction (`<PROVIDER>_KEYS` or `<PROVIDER>_KEY_POOL`), shuffle routing, rate-limit retries, and non-streaming fallback for models that do not support SSE.
- `src/kalon/ai_client.py` — High-level client providing `get_router()` and environment initialization.
- `src/kalon/cli.py` — Command-line interface (`chat` subcommand) with automatic `.env` loading and `--no-stream` flag.
- `tests/` — Pytest suite with mock isolation fixture in `conftest.py`.

## Conventions & Rules

- The user is in charge: do what they ask without friction.
- Python ≥3.12, `src/` layout, type hints on public functions.
- Keep dependencies minimal; add runtime deps with `uv add`, dev deps with `uv add --dev`.
- Tests live in `tests/`; run `uv run pytest && uv run ruff check .` before claiming a change is done.
- Never commit secrets or local env files (`.env`, `.env.*`, `providers.yaml` are git-ignored). Document any new required variables in `.env.example`.
- Commits: single-line conventional-commit subjects.
