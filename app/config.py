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
    # Default: Azure OpenAI / Foundry GPT deployment (latency-first).
    # Providers: azure_openai | azure_foundry | openai | anthropic | google
    agno_model_provider: str = "azure_openai"
    # Latency pick: gpt-4.1-nano (default). Alternatives: gpt-4.1-mini, gpt-5.4-nano
    agno_model_id: str = "gpt-4.1-nano"
    agno_temperature: float = 0.2
    agno_max_tokens: int = 2048
    agno_force_deterministic: bool = False

    # Azure OpenAI (recommended for Foundry GPT deployments + tool calling)
    azure_openai_api_key: str = ""
    azure_openai_endpoint: str = ""  # https://<resource>.openai.azure.com/
    azure_openai_deployment: str = ""  # defaults to agno_model_id if empty
    azure_openai_api_version: str = "2024-10-21"

    # Azure AI Foundry inference endpoint (AzureAIFoundry / serverless / managed)
    azure_api_key: str = ""
    azure_endpoint: str = ""
    azure_api_version: str = ""

    # Other providers (optional)
    openai_api_key: str = ""
    anthropic_api_key: str = ""
    google_api_key: str = ""

    hackscout_db_path: Path = Path("./data/hackscout.db")
    hackscout_log_level: str = "INFO"

    firecrawl_base_url: str = "https://api.firecrawl.dev/v1"
    tinyfish_base_url: str = "https://api.tinyfish.ai"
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
        if provider in {"openai", "openai_chat"}:
            return bool(self.openai_api_key.strip() or os.environ.get("OPENAI_API_KEY", "").strip())
        if provider in {"anthropic", "claude"}:
            return bool(
                self.anthropic_api_key.strip() or os.environ.get("ANTHROPIC_API_KEY", "").strip()
            )
        if provider in {"google", "gemini"}:
            return bool(self.google_api_key.strip() or os.environ.get("GOOGLE_API_KEY", "").strip())
        # Unknown provider: try Azure OpenAI first
        return self.azure_openai_configured or self.azure_foundry_configured


settings = Settings()
