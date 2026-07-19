from __future__ import annotations

import os
from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    firecrawl_api_key: str = ""
    tinyfish_api_key: str = ""
    apodex_api_key: str = ""

    # --- Agno model providers ---
    # azure_openai | azure_foundry | openrouter | openai | openai_compatible
    # | anthropic | google | azure_foundry_claude
    agno_model_provider: str = "azure_openai"
    agno_model_id: str = "gpt-4.1-nano"
    agno_temperature: float = 0.2
    agno_max_tokens: int = 2048
    agno_force_deterministic: bool = False

    # Azure OpenAI / Foundry GPT deployments
    azure_openai_api_key: str = ""
    azure_openai_endpoint: str = ""
    azure_openai_deployment: str = ""
    azure_openai_api_version: str = "2024-10-21"

    # Azure AI Foundry inference (AzureAIFoundry)
    azure_api_key: str = ""
    azure_endpoint: str = ""
    azure_api_version: str = ""

    # OpenAI (platform.openai.com)
    openai_api_key: str = ""
    openai_base_url: str = ""  # optional override

    # OpenRouter
    openrouter_api_key: str = ""
    openrouter_base_url: str = "https://openrouter.ai/api/v1"

    # Any OpenAI-compatible gateway (Together, Groq OpenAI mode, Ollama, vLLM, LiteLLM, …)
    # Used when AGNO_MODEL_PROVIDER=openai_compatible (aliases: openai_like, custom, compatible)
    openai_compatible_api_key: str = ""
    openai_compatible_base_url: str = ""  # e.g. https://api.together.xyz/v1

    # Other native providers
    anthropic_api_key: str = ""
    google_api_key: str = ""

    hackscout_db_path: Path = Path("./data/hackscout.db")
    hackscout_log_level: str = "INFO"
    hackscout_verification_max_age_hours: int = 72

    # Transport: stdio (local clients) | http | streamable-http | sse (remote)
    hackscout_transport: str = "stdio"
    hackscout_host: str = "0.0.0.0"
    hackscout_port: int = 8000
    hackscout_http_path: str = "/mcp"
    # Optional shared secret for remote until Clerk OAuth is wired.
    # Clients send: Authorization: Bearer <token>
    hackscout_bearer_token: str = ""

    firecrawl_base_url: str = "https://api.firecrawl.dev/v1"
    # TinyFish publishes separate public API hosts for each surface.
    tinyfish_search_base_url: str = "https://api.search.tinyfish.ai"
    tinyfish_fetch_base_url: str = "https://api.fetch.tinyfish.ai"
    tinyfish_agent_base_url: str = "https://agent.tinyfish.ai"
    apodex_base_url: str = "https://api.apodex.ai"

    @property
    def firecrawl_enabled(self) -> bool:
        return bool(self.firecrawl_api_key.strip())

    @property
    def tinyfish_enabled(self) -> bool:
        return bool(self.tinyfish_api_key.strip())

    @property
    def apodex_enabled(self) -> bool:
        return bool(self.apodex_api_key.strip())

    @property
    def azure_openai_configured(self) -> bool:
        key = self.azure_openai_api_key or os.environ.get("AZURE_OPENAI_API_KEY", "")
        endpoint = self.azure_openai_endpoint or os.environ.get("AZURE_OPENAI_ENDPOINT", "")
        return bool(key.strip() and endpoint.strip())

    @property
    def azure_foundry_configured(self) -> bool:
        key = self.azure_api_key or os.environ.get("AZURE_API_KEY", "")
        endpoint = self.azure_endpoint or os.environ.get("AZURE_ENDPOINT", "")
        return bool(key.strip() and endpoint.strip())

    @property
    def openrouter_configured(self) -> bool:
        return bool(
            self.openrouter_api_key.strip()
            or os.environ.get("OPENROUTER_API_KEY", "").strip()
        )

    @property
    def openai_configured(self) -> bool:
        return bool(self.openai_api_key.strip() or os.environ.get("OPENAI_API_KEY", "").strip())

    @property
    def openai_compatible_configured(self) -> bool:
        key = (
            self.openai_compatible_api_key
            or self.openai_api_key
            or os.environ.get("OPENAI_COMPATIBLE_API_KEY", "")
            or os.environ.get("OPENAI_API_KEY", "")
        )
        base = self.openai_compatible_base_url or os.environ.get(
            "OPENAI_COMPATIBLE_BASE_URL", ""
        )
        return bool(key.strip() and base.strip())

    @property
    def agno_enabled(self) -> bool:
        if self.agno_force_deterministic:
            return False
        provider = self.agno_model_provider.lower().strip()
        if provider in {"azure", "azure_openai", "azure-openai", "foundry_openai"}:
            return self.azure_openai_configured
        if provider in {"azure_foundry", "azure-foundry", "azure_ai_foundry", "foundry"}:
            return self.azure_foundry_configured
        if provider in {"azure_foundry_claude", "azure-foundry-claude"}:
            return self.azure_foundry_configured or bool(
                os.environ.get("ANTHROPIC_FOUNDRY_RESOURCE", "").strip()
            )
        if provider in {"openrouter"}:
            return self.openrouter_configured
        if provider in {
            "openai_compatible",
            "openai_like",
            "openai-compatible",
            "compatible",
            "custom",
        }:
            return self.openai_compatible_configured
        if provider in {"openai", "openai_chat"}:
            return self.openai_configured
        if provider in {"anthropic", "claude"}:
            return bool(
                self.anthropic_api_key.strip() or os.environ.get("ANTHROPIC_API_KEY", "").strip()
            )
        if provider in {"google", "gemini"}:
            return bool(self.google_api_key.strip() or os.environ.get("GOOGLE_API_KEY", "").strip())
        return (
            self.azure_openai_configured
            or self.azure_foundry_configured
            or self.openrouter_configured
            or self.openai_compatible_configured
            or self.openai_configured
        )


settings = Settings()
