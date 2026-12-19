# kalon

An early-stage Python project.

## Status

Early: the CLI can stream a single prompt through LiteLLM. No conversation
history or tool use yet.

## Setup

```sh
uv sync
```

## Usage

Configure your model and API keys in `.env` (git-ignored):

```sh
cp .env.example .env
```

You can provide single keys or comma-separated key pools for automatic load balancing and rate-limit retries via `litellm.Router`:

```sh
KALON_MODEL=gemini/gemma-4-31b-it
GEMINI_KEYS="key1,key2,key3"
```

Then run the CLI (`.env` is loaded automatically):

```sh
uv run kalon chat "Explain the name Kalon."
```

Flags:
- `-m`, `--model`: Overrides `KALON_MODEL`.
- `--system`: Sets an optional system prompt.
- `--no-stream`: Disables streaming and waits for the full response before printing.

## Development

```sh
uv run kalon          # CLI (prints the version)
uv run pytest         # tests
uv run ruff check .   # lint
uv run ruff format .  # format
```

## Layout

- `src/kalon/` — package code
- `tests/` — tests
