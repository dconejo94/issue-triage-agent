from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    model_dir: str = "model"
    git_sha: str = "dev"

    # Below this baseline confidence, the agent asks the LLM for a second opinion.
    confidence_threshold: float = 0.6

    # none | openai | azure | fake  ("fake" is a stand-in used in tests and drills)
    llm_provider: str = "none"
    llm_model: str = "gpt-4o-mini"
    # Seconds to wait for the LLM before falling back. 0 means no timeout.
    llm_timeout_s: float = 2.0

    # Circuit breaker: after this many LLM failures in a row, skip the LLM for a while.
    breaker_failures: int = 5
    breaker_cooldown_s: float = 30.0

    # Fault injection for game-day drills. Only affects the fake provider.
    fake_llm_latency_ms: int = 0


@lru_cache
def get_settings() -> Settings:
    return Settings()
