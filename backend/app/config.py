"""Application configuration loaded from environment variables."""

from functools import lru_cache
from pathlib import Path
from typing import Literal

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict

ProviderName = Literal["groq", "openai", "gemini", "ollama", "local"]


class Settings(BaseSettings):
    """Centralized runtime settings for camelCase."""

    model_config = SettingsConfigDict(
        env_file=(".env", "../.env"),
        env_file_encoding="utf-8",
        extra="ignore",
    )

    app_name: str = "camelCase"
    environment: str = Field(default="development", alias="ENVIRONMENT")

    # Database: supports postgresql+asyncpg://, postgresql:// (auto-upgraded), or sqlite+aiosqlite:///
    database_url: str = Field(default="", alias="DATABASE_URL")
    postgres_probe_url: str = Field(
        default="postgresql+asyncpg://camelcase:camelcase@127.0.0.1:5432/camelcase",
        alias="POSTGRES_PROBE_URL",
    )
    sqlite_fallback_path: str = Field(
        default=str(Path(__file__).resolve().parents[2] / "camelcase.db"),
        alias="SQLITE_FALLBACK_PATH",
    )

    # Security / JWT / OAuth 2.0
    jwt_secret: str = Field(
        default="camelcase-dev-secret-override-in-production-9f8e7d6c5b4a",
        alias="JWT_SECRET",
    )
    jwt_algorithm: str = "HS256"
    jwt_expire_hours: int = 168
    public_base_url: str = Field(default="http://127.0.0.1:8000", alias="PUBLIC_BASE_URL")
    github_client_id: str = Field(default="", alias="GITHUB_CLIENT_ID")
    github_client_secret: str = Field(default="", alias="GITHUB_CLIENT_SECRET")
    google_client_id: str = Field(default="", alias="GOOGLE_CLIENT_ID")
    google_client_secret: str = Field(default="", alias="GOOGLE_CLIENT_SECRET")

    # LLM Providers
    default_provider: ProviderName = Field(default="local", alias="LLM_PROVIDER")
    groq_api_key: str = Field(default="", alias="GROQ_API_KEY")
    groq_model: str = Field(default="llama-3.3-70b-versatile", alias="GROQ_MODEL")
    openai_api_key: str = Field(default="", alias="OPENAI_API_KEY")
    openai_model: str = Field(default="gpt-4o-mini", alias="OPENAI_MODEL")
    gemini_api_key: str = Field(default="", alias="GEMINI_API_KEY")
    gemini_model: str = Field(default="gemini-2.5-flash", alias="GEMINI_MODEL")
    ollama_base_url: str = Field(default="http://127.0.0.1:11434", alias="OLLAMA_BASE_URL")
    ollama_model: str = Field(default="qwen2.5-coder:7b", alias="OLLAMA_MODEL")

    # Retrieval & Verification
    embedding_dim: int = 128
    groundedness_threshold: float = 0.75
    max_critique_retries: int = 2

    # Sandbox safety bounds
    sandbox_timeout_seconds: float = 2.5
    sandbox_memory_mb: int = 256

    def normalized_database_url(self) -> str:
        """Normalize postgres connection strings to SQLAlchemy asyncpg format."""
        raw = self.database_url.strip()
        if not raw:
            return ""
        if raw.startswith("postgres://"):
            return "postgresql+asyncpg://" + raw[len("postgres://") :]
        if raw.startswith("postgresql://"):
            return "postgresql+asyncpg://" + raw[len("postgresql://") :]
        return raw

    def detect_active_provider(self, override: str | None = None) -> tuple[ProviderName, str]:
        """Resolve which LLM provider and model to run for a turn."""
        if override in ("groq", "openai", "gemini", "ollama", "local"):
            chosen: ProviderName = override  # type: ignore[assignment]
        elif self.default_provider != "local":
            chosen = self.default_provider
        elif len(self.groq_api_key.strip()) > 10:
            chosen = "groq"
        elif len(self.openai_api_key.strip()) > 10:
            chosen = "openai"
        elif len(self.gemini_api_key.strip()) > 10:
            chosen = "gemini"
        else:
            chosen = "local"

        models: dict[ProviderName, str] = {
            "groq": self.groq_model,
            "openai": self.openai_model,
            "gemini": self.gemini_model,
            "ollama": self.ollama_model,
            "local": "deterministic-rrf-synthesizer",
        }
        return chosen, models[chosen]


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    """Return cached singleton settings."""
    return Settings()
