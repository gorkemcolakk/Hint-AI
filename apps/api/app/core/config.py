from typing import Self

from pydantic import AliasChoices, Field, field_validator, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

LLM_PROVIDERS = ("mock", "demo", "http", "gemini", "openai")


class Settings(BaseSettings):
    """Uygulama ayarları. Değerler .env dosyasından veya HINT_* ortam değişkenlerinden okunur."""

    service_name: str = "hint-ai-api"
    environment: str = "local"
    database_url: str = "postgresql://hint:hint@db:5432/hint"
    async_database_url: str = "postgresql+asyncpg://hint:hint@db:5432/hint"
    redis_url: str = "redis://redis:6379/0"
    jwt_secret: str = "dev-secret-change-me-0123456789abcdef"
    jwt_algorithm: str = "HS256"
    access_token_ttl_minutes: int = 15
    child_token_ttl_minutes: int = 30
    refresh_token_ttl_days: int = 30
    # Expo web istemcisinin API'yi çağırabileceği origin'ler (ortamda JSON liste).
    cors_origins: list[str] = Field(default_factory=lambda: ["http://localhost:8081"])
    # Yalnızca yerel deneme: eşleştirmesiz demo oturumu açan /v1/dev uçları. Canlıda ASLA açmayın.
    dev_shortcuts: bool = False

    # LLM Gateway
    llm_provider: str = Field(
        default="mock",
        validation_alias=AliasChoices("LLM_PROVIDER", "HINT_LLM_PROVIDER", "llm_provider"),
    )
    llm_base_url: str = Field(
        default="https://generativelanguage.googleapis.com/v1beta/openai",
        validation_alias=AliasChoices("LLM_BASE_URL", "HINT_LLM_BASE_URL", "llm_base_url"),
    )
    llm_model: str = Field(
        default="gemini-3.6-flash",
        validation_alias=AliasChoices("LLM_MODEL", "HINT_LLM_MODEL", "llm_model"),
    )
    llm_judge_model: str = Field(
        default="",
        validation_alias=AliasChoices("LLM_JUDGE_MODEL", "HINT_LLM_JUDGE_MODEL", "llm_judge_model"),
    )
    # Çözücü ve cevap değerlendirici (doğruluk kritik, soru başına bir kez); boşsa llm_model.
    llm_solver_model: str = Field(
        default="",
        validation_alias=AliasChoices(
            "LLM_SOLVER_MODEL", "HINT_LLM_SOLVER_MODEL", "llm_solver_model"
        ),
    )
    llm_api_key: str = Field(
        default="",
        validation_alias=AliasChoices("LLM_API_KEY", "HINT_LLM_API_KEY", "llm_api_key"),
    )
    llm_timeout_seconds: float = Field(
        default=90.0,
        validation_alias=AliasChoices(
            "LLM_TIMEOUT_SECONDS", "HINT_LLM_TIMEOUT_SECONDS", "llm_timeout_seconds"
        ),
    )
    llm_max_retries: int = Field(
        default=1,
        validation_alias=AliasChoices("LLM_MAX_RETRIES", "HINT_LLM_MAX_RETRIES", "llm_max_retries"),
    )
    llm_daily_call_limit_per_child: int = Field(
        default=50,
        validation_alias=AliasChoices(
            "LLM_DAILY_CALL_LIMIT_PER_CHILD",
            "HINT_LLM_DAILY_CALL_LIMIT_PER_CHILD",
            "llm_daily_call_limit_per_child",
        ),
    )
    # Kural kontrolünü geçen her ipucu ayrıca LLM yargıca sorulur (Hint Engine 7b).
    leak_judge_enabled: bool = True
    llm_pricing: dict[str, dict[str, float]] = Field(
        default_factory=lambda: {
            "gemini-2.5-flash": {"input_per_million": 0.075, "output_per_million": 0.30},
            "gemini-1.5-flash": {"input_per_million": 0.075, "output_per_million": 0.30},
            "gemini-1.5-pro": {"input_per_million": 1.25, "output_per_million": 5.00},
            "mock": {"input_per_million": 0.0, "output_per_million": 0.0},
            "default": {"input_per_million": 0.15, "output_per_million": 0.60},
        }
    )

    model_config = SettingsConfigDict(env_file=".env", env_prefix="HINT_", extra="ignore")

    @field_validator("llm_provider")
    @classmethod
    def _validate_llm_provider(cls, value: str) -> str:
        # Yazım hatası canlıda sessizce sahte sağlayıcıya düşmesin; uygulama açılırken hata versin.
        normalized = value.lower().strip()
        if normalized not in LLM_PROVIDERS:
            raise ValueError(f"LLM_PROVIDER şunlardan biri olmalı: {', '.join(LLM_PROVIDERS)}")
        return normalized

    @model_validator(mode="after")
    def _dev_shortcuts_only_local(self) -> Self:
        # Kimlik doğrulamasını atlayan demo girişleri yalnızca yerel ortamda açılabilir.
        if self.dev_shortcuts and self.environment != "local":
            raise ValueError("HINT_DEV_SHORTCUTS yalnızca HINT_ENVIRONMENT=local iken açılabilir")
        return self


settings = Settings()
