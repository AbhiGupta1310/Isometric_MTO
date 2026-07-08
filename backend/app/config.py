"""Application configuration using pydantic-settings."""

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Application settings loaded from environment variables / .env file."""

    gemini_api_key: str = ""
    openrouter_api_key: str = ""
    max_file_size_mb: int = 20
    upload_dir: str = "./uploads"

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    @property
    def use_mock(self) -> bool:
        """Return True if no API key is configured, triggering mock pipeline."""
        return not (self.gemini_api_key.strip() or self.openrouter_api_key.strip())

    @property
    def max_file_size_bytes(self) -> int:
        """Return max file size in bytes."""
        return self.max_file_size_mb * 1024 * 1024

    @property
    def allowed_extensions(self) -> list[str]:
        """Allowed file upload extensions."""
        return [".png", ".jpg", ".jpeg", ".pdf"]

    @property
    def allowed_content_types(self) -> list[str]:
        """Allowed MIME content types."""
        return [
            "image/png",
            "image/jpeg",
            "image/jpg",
            "application/pdf",
        ]


settings = Settings()
