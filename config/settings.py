from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    SERVICEBUS_CONNECTION_STRING: str

    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8")


@lru_cache
def get_settings() -> Settings:
    """Load and cache the application settings.

    Returns:
        The validated application settings singleton.

    Raises:
        ValidationError: When required environment settings are missing or invalid.
    """
    return Settings()


settings = get_settings()
