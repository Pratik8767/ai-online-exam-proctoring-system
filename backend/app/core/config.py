"""Application settings, read from environment variables or the .env file."""

from pathlib import Path

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict

PROJECT_ROOT = Path(__file__).resolve().parents[3]
FRONTEND_DIR = PROJECT_ROOT / "frontend"
DATA_DIR = PROJECT_ROOT / "backend" / "data"


class Settings(BaseSettings):
    """All values that may differ between machines."""

    model_config = SettingsConfigDict(env_file=PROJECT_ROOT / ".env", extra="ignore")

    app_name: str = "Online Examination System"
    secret_key: str = Field(min_length=32)
    database_url: str = f"sqlite:///{(DATA_DIR / 'exam.db').as_posix()}"
    login_hours: int = 8
    cookie_secure: bool = False
    bcrypt_rounds: int = 12
    public_url: str = ""


settings = Settings()
