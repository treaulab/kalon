import os

import pytest


@pytest.fixture(autouse=True)
def isolate_test_environment(monkeypatch):
    """Ensure local .env and environment variables do not leak into unit tests."""
    monkeypatch.setenv("KALON_SKIP_DOTENV", "1")
    for key in list(os.environ.keys()):
        if any(
            prov in key
            for prov in [
                "GEMINI",
                "GROQ",
                "OPENROUTER",
                "OPENAI",
                "ANTHROPIC",
                "TEST_",
                "KALON_MODEL",
            ]
        ):
            monkeypatch.delenv(key, raising=False)
