import types
from unittest.mock import MagicMock

from kalon.router import (
    build_router,
    completion_stream,
    extract_provider,
    get_key_pool,
)


def test_extract_provider():
    assert extract_provider("gemini/gemma-4-31b-it") == "gemini"
    assert extract_provider("openai/gpt-4o") == "openai"
    assert extract_provider("ollama") == "ollama"


def test_get_key_pool_from_key_pool(monkeypatch):
    monkeypatch.setenv("TEST_KEY_POOL", "key1, key2, key3")
    keys = get_key_pool("test")
    assert keys == ["key1", "key2", "key3"]


def test_get_key_pool_from_api_keys(monkeypatch):
    monkeypatch.setenv("TEST_API_KEYS", "k1,k2")
    keys = get_key_pool("test")
    assert keys == ["k1", "k2"]


def test_get_key_pool_from_single_key(monkeypatch):
    monkeypatch.setenv("TEST_API_KEY", "single_key")
    keys = get_key_pool("test")
    assert keys == ["single_key"]


def test_get_key_pool_from_yaml(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    (tmp_path / "providers.yaml").write_text("providers:\n  gemini:\n    - keyA\n    - keyB\n")
    keys = get_key_pool("gemini")
    assert keys == ["keyA", "keyB"]


def test_build_router_with_keys(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    monkeypatch.setenv("GEMINI_KEY_POOL", "key1,key2")
    router = build_router("gemini/gemini-2.5-flash")
    assert len(router.model_list) == 2
    assert router.model_list[0]["litellm_params"]["api_key"] == "key1"
    assert router.model_list[1]["litellm_params"]["api_key"] == "key2"


def test_completion_stream_fallback_on_stream_failure():
    router = MagicMock()

    # Streaming fails with an exception
    def completion_mock(**kwargs):
        if kwargs.get("stream"):
            raise RuntimeError("Streaming not supported on this model")
        return types.SimpleNamespace(
            choices=[types.SimpleNamespace(message=types.SimpleNamespace(content="fallback text"))]
        )

    router.completion.side_effect = completion_mock

    chunks = list(completion_stream("hi", "test/model", stream=True, router=router))
    assert chunks == ["fallback text"]
