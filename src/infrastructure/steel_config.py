from pydantic_settings import BaseSettings, SettingsConfigDict


class SteelConfig(BaseSettings):
    """Steel.dev configuration."""

    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    STEEL_API_KEY: str
    STEEL_CONNECT_URL: str = "wss://connect.steel.dev"

    # Session defaults
    SESSION_TIMEOUT: int = 1800  # 30 minutes
    VIEWPORT_WIDTH: int = 1920
    VIEWPORT_HEIGHT: int = 1080

    # Features
    ENABLE_PROXY: bool = True
    ENABLE_CAPTCHA_SOLVING: bool = True
