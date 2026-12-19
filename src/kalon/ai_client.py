"""LiteLLM Router client for kalon."""

import os

from litellm import Router

from kalon.router import build_router, completion_stream, load_environment

# 1. Load .env into environment variables
load_environment()


def get_router(model: str | None = None) -> Router:
    """Return a configured litellm.Router for the given or default model."""
    selected_model = model or os.environ.get("KALON_MODEL", "gemini/gemma-4-31b-it")
    return build_router(selected_model)


__all__ = ["build_router", "completion_stream", "get_router", "load_environment"]
