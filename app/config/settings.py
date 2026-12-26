from pathlib import Path
from typing import List
from pydantic_settings import BaseSettings, SettingsConfigDict


# Project root, so .env is found whatever folder the server is started from
BASE_DIR = Path(__file__).resolve().parents[2]


class Settings(BaseSettings):
    """
    Application Settings configuration.
    Loads values from environment variables or .env file if available.
    """
    TITLE: str = "OrchestrAI Backend"
    VERSION: str = "1.0.0"
    DEBUG: bool = False
    USE_MOCK_DATA: bool = False

    # CORS Configuration
    ALLOWED_ORIGINS: List[str] = [
        "http://localhost:3000",
        "http://localhost:8080",
    ]

    # Gemini API Configuration
    GEMINI_API_KEY: str = ""
    MODEL_NAME: str = "gemini-2.5-flash"



    model_config = SettingsConfigDict(
        env_file=BASE_DIR / ".env",
        env_file_encoding="utf-8",
        case_sensitive=True,
        extra="ignore",
    )

    MONGODB_URI: str = "mongodb://localhost:27017"
    DATABASE_NAME: str = "orchestrai"


settings = Settings()

