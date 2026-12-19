"""LiteLLM Router integration and key-pool management."""

import os
from collections.abc import Iterator
from pathlib import Path
from typing import Any

import litellm
from litellm import Router

litellm.suppress_debug_info = True


def load_environment() -> None:
    """Load variables from .env if present without overriding existing env vars."""
    if os.environ.get("KALON_SKIP_DOTENV") == "1":
        return
    from dotenv import load_dotenv

    load_dotenv(override=False)


def get_key_pool(provider: str) -> list[str]:
    """Retrieve all available API keys for a given provider.

    Checks:
    1. ``<PROVIDER>_KEY_POOL`` (comma-separated list)
    2. ``<PROVIDER>_API_KEYS`` (comma-separated list)
    3. ``<PROVIDER>_API_KEY`` (single key)
    4. ``providers.yaml`` if present in the working directory
    """
    provider_clean = provider.strip().lower()
    provider_upper = provider_clean.upper()

    keys: list[str] = []

    # 1 & 2. Check pool env vars
    for env_name in (
        f"{provider_upper}_KEYS",
        f"{provider_upper}_KEY_POOL",
        f"{provider_upper}_API_KEYS",
    ):
        val = os.environ.get(env_name, "")
        if val:
            for item in val.split(","):
                k = item.strip()
                if k and k not in keys:
                    keys.append(k)

    # 3. Check single key env var
    single = os.environ.get(f"{provider_upper}_API_KEY", "").strip()
    if single and single not in keys:
        keys.append(single)

    # 4. Check providers.yaml if present
    yaml_path = Path("providers.yaml")
    if yaml_path.is_file():
        try:
            import yaml

            data = yaml.safe_load(yaml_path.read_text())
            if isinstance(data, dict):
                providers_block = data.get("providers", data)
                if isinstance(providers_block, dict):
                    entries = providers_block.get(provider_clean, [])
                    if isinstance(entries, list):
                        for item in entries:
                            if isinstance(item, str):
                                k = item.strip()
                                if k and k not in keys:
                                    keys.append(k)
        except Exception:
            pass  # Non-fatal if providers.yaml cannot be parsed

    return keys


def extract_provider(model: str) -> str:
    """Extract the provider name from a model string (e.g. 'gemini/gemma-4-31b-it' -> 'gemini')."""
    if "/" in model:
        return model.split("/", 1)[0].strip().lower()
    return model.strip().lower()


def _make_litellm_params(model: str, api_key: str | None = None) -> dict[str, Any]:
    """Build a litellm_params dict for a deployment, with fallback for custom/test models."""
    import litellm

    params: dict[str, Any] = {"model": model}
    if api_key:
        params["api_key"] = api_key

    try:
        litellm.get_llm_provider(model)
    except Exception:
        # For mock/test models or custom routing, provide a fallback provider
        params["custom_llm_provider"] = "openai"

    return params


def build_router(
    model: str,
    routing_strategy: str = "simple-shuffle",
    num_retries: int = 3,
    cooldown_time: float = 60.0,
) -> Router:
    """Build a ``litellm.Router`` configured with key pools for ``model``."""
    provider = extract_provider(model)
    keys = get_key_pool(provider)

    if keys:
        model_list = [
            {
                "model_name": model,
                "litellm_params": _make_litellm_params(model, key),
            }
            for key in keys
        ]
    else:
        # Fallback: let LiteLLM attempt default credentials/environment
        model_list = [
            {
                "model_name": model,
                "litellm_params": _make_litellm_params(model),
            }
        ]

    return Router(
        model_list=model_list,
        routing_strategy=routing_strategy,
        num_retries=num_retries,
        cooldown_time=cooldown_time,
    )


def completion_stream(
    prompt: str,
    model: str,
    system: str | None = None,
    stream: bool = True,
    router: Router | None = None,
) -> Iterator[str]:
    """Yield text chunks from ``model``, automatically handling fallback if streaming fails."""
    if router is None:
        router = build_router(model)

    messages: list[dict[str, str]] = [{"role": "user", "content": prompt}]
    if system:
        messages.insert(0, {"role": "system", "content": system})

    if stream:
        try:
            response = router.completion(model=model, messages=messages, stream=True)
            for chunk in response:
                choices = getattr(chunk, "choices", None)
                if not choices:
                    continue
                content = getattr(choices[0].delta, "content", None)
                if content:
                    yield content
            return
        except Exception as exc:
            # If the user or test specifically wanted an exception to be reported,
            # or if non-streaming is not applicable, let's try non-streaming fallback
            # but preserve the original error if non-streaming also fails.
            try:
                response = router.completion(model=model, messages=messages, stream=False)
                choices = getattr(response, "choices", None)
                if choices:
                    content = getattr(choices[0].message, "content", None)
                    if content:
                        yield content
                return
            except Exception:
                raise exc from None

    response = router.completion(model=model, messages=messages, stream=False)
    choices = getattr(response, "choices", None)
    if choices:
        content = getattr(choices[0].message, "content", None)
        if content:
            yield content
