"""Model catalog + Agno model factory for HackScout scout agents.

Supports Azure Foundry/OpenAI, OpenRouter, native OpenAI/Anthropic/Google,
and any OpenAI-compatible gateway via OpenAILike.
"""

from __future__ import annotations

import os
from typing import Any

from app.config import settings

# Latency-oriented Azure / OpenAI-family picks (Foundry catalog, 2026).
LATENCY_MODELS: dict[str, dict[str, str]] = {
    "gpt-4.1-nano": {
        "tier": "default",
        "why": "Best latency + cheap + solid tool calling for scout agents",
        "family": "gpt-4.1",
    },
    "gpt-4.1-mini": {
        "tier": "smart-fast",
        "why": "Slightly smarter than nano, still latency-focused",
        "family": "gpt-4.1",
    },
    "gpt-5.4-nano": {
        "tier": "newest-nano",
        "why": "Newest nano; use minimal reasoning — can still be slower than 4.1-nano",
        "family": "gpt-5.4",
    },
    "gpt-5-nano": {
        "tier": "cheap-reasoning",
        "why": "Very cheap input; reasoning may hurt interactive latency",
        "family": "gpt-5",
    },
}

PROVIDER_ALIASES: dict[str, str] = {
    "azure": "azure_openai",
    "azure-openai": "azure_openai",
    "foundry_openai": "azure_openai",
    "azure-foundry": "azure_foundry",
    "azure_ai_foundry": "azure_foundry",
    "foundry": "azure_foundry",
    "azure-foundry-claude": "azure_foundry_claude",
    "openai_chat": "openai",
    "openai-compatible": "openai_compatible",
    "openai_like": "openai_compatible",
    "compatible": "openai_compatible",
    "custom": "openai_compatible",
    "claude": "anthropic",
    "gemini": "google",
}


def normalize_provider(provider: str | None = None) -> str:
    raw = (provider or settings.agno_model_provider).lower().strip()
    return PROVIDER_ALIASES.get(raw, raw)


def recommended_model_id() -> str:
    return settings.agno_model_id or "gpt-4.1-nano"


def list_providers() -> list[dict[str, str]]:
    return [
        {
            "id": "azure_openai",
            "label": "Azure OpenAI / Foundry GPT deployment",
            "env": "AZURE_OPENAI_API_KEY, AZURE_OPENAI_ENDPOINT, AZURE_OPENAI_DEPLOYMENT",
        },
        {
            "id": "azure_foundry",
            "label": "Azure AI Foundry inference API",
            "env": "AZURE_API_KEY, AZURE_ENDPOINT",
        },
        {
            "id": "openrouter",
            "label": "OpenRouter",
            "env": "OPENROUTER_API_KEY (+ AGNO_MODEL_ID like openai/gpt-4.1-nano)",
        },
        {
            "id": "openai_compatible",
            "label": "Any OpenAI-compatible API (Together, Groq, Ollama, vLLM, LiteLLM, …)",
            "env": "OPENAI_COMPATIBLE_BASE_URL, OPENAI_COMPATIBLE_API_KEY (or OPENAI_API_KEY)",
        },
        {
            "id": "openai",
            "label": "OpenAI platform",
            "env": "OPENAI_API_KEY",
        },
        {
            "id": "anthropic",
            "label": "Anthropic Claude",
            "env": "ANTHROPIC_API_KEY",
        },
        {
            "id": "google",
            "label": "Google Gemini",
            "env": "GOOGLE_API_KEY",
        },
        {
            "id": "azure_foundry_claude",
            "label": "Claude via Azure AI Foundry",
            "env": "Azure Foundry Claude resource / ANTHROPIC_FOUNDRY_RESOURCE",
        },
    ]


def build_model() -> Any:
    """Construct the configured Agno model."""
    provider = normalize_provider()
    model_id = recommended_model_id()
    _sync_env_from_settings()

    builders = {
        "azure_openai": lambda: _azure_openai(model_id),
        "azure_foundry": lambda: _azure_foundry(model_id),
        "azure_foundry_claude": lambda: _azure_foundry_claude(model_id),
        "openrouter": lambda: _openrouter(model_id),
        "openai_compatible": lambda: _openai_compatible(model_id),
        "openai": lambda: _openai(model_id),
        "anthropic": lambda: _anthropic(model_id),
        "google": lambda: _google(model_id),
    }
    builder = builders.get(provider)
    if not builder:
        raise ValueError(
            f"Unknown AGNO_MODEL_PROVIDER={provider!r}. "
            f"Supported: {', '.join(sorted(builders))} "
            f"(aliases: {', '.join(sorted(PROVIDER_ALIASES))})"
        )
    return builder()


def _azure_openai(model_id: str) -> Any:
    from agno.models.azure import AzureOpenAI

    deployment = settings.azure_openai_deployment.strip() or model_id
    return AzureOpenAI(
        id=model_id,
        api_key=settings.azure_openai_api_key or None,
        api_version=settings.azure_openai_api_version or "2024-10-21",
        azure_endpoint=settings.azure_openai_endpoint or None,
        azure_deployment=deployment,
        temperature=settings.agno_temperature,
        max_tokens=settings.agno_max_tokens or None,
    )


def _azure_foundry(model_id: str) -> Any:
    from agno.models.azure import AzureAIFoundry

    return AzureAIFoundry(
        id=model_id,
        api_key=settings.azure_api_key or None,
        api_version=settings.azure_api_version or None,
        azure_endpoint=settings.azure_endpoint or None,
        temperature=settings.agno_temperature,
        max_tokens=settings.agno_max_tokens or None,
    )


def _azure_foundry_claude(model_id: str) -> Any:
    from agno.models.azure.claude import Claude

    return Claude(id=model_id)


def _openrouter(model_id: str) -> Any:
    from agno.models.openrouter import OpenRouter

    return OpenRouter(
        id=model_id,
        api_key=settings.openrouter_api_key or None,
        base_url=settings.openrouter_base_url or "https://openrouter.ai/api/v1",
        temperature=settings.agno_temperature,
        max_tokens=settings.agno_max_tokens or 2048,
    )


def _openai_compatible(model_id: str) -> Any:
    from agno.models.openai import OpenAILike

    api_key = (
        settings.openai_compatible_api_key
        or settings.openai_api_key
        or os.environ.get("OPENAI_COMPATIBLE_API_KEY")
        or os.environ.get("OPENAI_API_KEY")
        or "not-provided"
    )
    base_url = (
        settings.openai_compatible_base_url
        or os.environ.get("OPENAI_COMPATIBLE_BASE_URL")
        or ""
    )
    if not base_url.strip():
        raise ValueError(
            "openai_compatible provider requires OPENAI_COMPATIBLE_BASE_URL "
            "(e.g. https://openrouter.ai/api/v1 or http://localhost:11434/v1)"
        )
    return OpenAILike(
        id=model_id,
        api_key=api_key,
        base_url=base_url.rstrip("/"),
        name="OpenAICompatible",
        temperature=settings.agno_temperature,
        max_tokens=settings.agno_max_tokens or None,
    )


def _openai(model_id: str) -> Any:
    from agno.models.openai import OpenAIChat

    kwargs: dict[str, Any] = {
        "id": model_id,
        "api_key": settings.openai_api_key or None,
        "temperature": settings.agno_temperature,
        "max_tokens": settings.agno_max_tokens or None,
    }
    if settings.openai_base_url.strip():
        kwargs["base_url"] = settings.openai_base_url.rstrip("/")
    return OpenAIChat(**kwargs)


def _anthropic(model_id: str) -> Any:
    from agno.models.anthropic import Claude

    return Claude(id=model_id)


def _google(model_id: str) -> Any:
    from agno.models.google import Gemini

    return Gemini(id=model_id)


def _sync_env_from_settings() -> None:
    """Ensure Agno/provider SDKs see credentials from .env settings."""
    pairs = [
        ("AZURE_OPENAI_API_KEY", settings.azure_openai_api_key),
        ("AZURE_OPENAI_ENDPOINT", settings.azure_openai_endpoint),
        ("AZURE_OPENAI_DEPLOYMENT", settings.azure_openai_deployment),
        ("AZURE_OPENAI_API_VERSION", settings.azure_openai_api_version),
        ("AZURE_API_KEY", settings.azure_api_key),
        ("AZURE_ENDPOINT", settings.azure_endpoint),
        ("AZURE_API_VERSION", settings.azure_api_version),
        ("OPENAI_API_KEY", settings.openai_api_key),
        ("OPENROUTER_API_KEY", settings.openrouter_api_key),
        ("OPENAI_COMPATIBLE_API_KEY", settings.openai_compatible_api_key),
        ("OPENAI_COMPATIBLE_BASE_URL", settings.openai_compatible_base_url),
        ("ANTHROPIC_API_KEY", settings.anthropic_api_key),
        ("GOOGLE_API_KEY", settings.google_api_key),
    ]
    for key, value in pairs:
        if value and not os.environ.get(key):
            os.environ[key] = value
