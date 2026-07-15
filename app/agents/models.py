"""Model catalog + Agno model factory for HackScout scout agents.

Latency-first picks from Microsoft Foundry (as of 2026):
- Prefer GPT-4.1 family for low TTFT / snappy tool loops (non-reasoning).
- GPT-5.x nano is cheaper on input but reasoning can add latency.
"""

from __future__ import annotations

import os
from typing import Any

from app.config import settings

# Recommended Foundry / Azure OpenAI deployments for this product.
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


def recommended_model_id() -> str:
    return settings.agno_model_id or "gpt-4.1-nano"


def build_model() -> Any:
    """Construct the configured Agno model."""
    provider = settings.agno_model_provider.lower().strip()
    model_id = recommended_model_id()
    _sync_env_from_settings()

    if provider in {"azure", "azure_openai", "azure-openai", "foundry_openai"}:
        return _azure_openai(model_id)
    if provider in {"azure_foundry", "azure-foundry", "azure_ai_foundry", "foundry"}:
        return _azure_foundry(model_id)
    if provider in {"azure_foundry_claude", "azure-foundry-claude"}:
        from agno.models.azure.claude import Claude

        return Claude(id=model_id)
    if provider in {"openai", "openai_chat"}:
        from agno.models.openai import OpenAIChat

        return OpenAIChat(id=model_id)
    if provider in {"anthropic", "claude"}:
        from agno.models.anthropic import Claude

        return Claude(id=model_id)
    if provider in {"google", "gemini"}:
        from agno.models.google import Gemini

        return Gemini(id=model_id)

    # Product default: Azure OpenAI / Foundry GPT deployment
    return _azure_openai(model_id)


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
        ("ANTHROPIC_API_KEY", settings.anthropic_api_key),
        ("GOOGLE_API_KEY", settings.google_api_key),
    ]
    for key, value in pairs:
        if value and not os.environ.get(key):
            os.environ[key] = value
