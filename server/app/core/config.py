
import os
from pathlib import Path

from dotenv import load_dotenv

load_dotenv(Path(__file__).resolve().parents[2] / ".env")


class Settings:
    APP_NAME: str = "AI PDF Chat"
    APP_VERSION: str = "1.0.0"

    OLLAMA_BASE_URL: str = os.getenv(
        "OLLAMA_BASE_URL",
        "http://localhost:11434"
    )

    LLM_MODEL: str = os.getenv(
        "LLM_MODEL",
        "qwen2.5:0.5b"
    )

    EMBEDDING_MODEL: str = os.getenv(
        "EMBEDDING_MODEL",
        "qwen3-embedding:0.6b"
    )

    CHROMA_DB_PATH: str = "data/chroma_db"
    UPLOAD_DIR: str = "data/uploads"

    DATABASE_URL: str = os.getenv("DATABASE_URL")
    JWT_SECRET_KEY: str = os.getenv("JWT_SECRET_KEY", "")
    ACCESS_TOKEN_EXPIRE_MINUTES: int = int(
        os.getenv("ACCESS_TOKEN_EXPIRE_MINUTES", "15")
    )
    REFRESH_TOKEN_EXPIRE_DAYS: int = int(
        os.getenv("REFRESH_TOKEN_EXPIRE_DAYS", "7")
    )
    AUTH_COOKIE_SECURE: bool = (
        os.getenv("AUTH_COOKIE_SECURE", "true").lower() == "true"
    )
    FRONTEND_ORIGINS: list[str] = [
        origin.strip()
        for origin in os.getenv(
            "FRONTEND_ORIGINS",
            (
                "http://localhost:3000,http://127.0.0.1:3000,"
                "http://localhost:3001,http://127.0.0.1:3001"
            ),
        ).split(",")
        if origin.strip()
    ]
        # Ollama LLM generation settings
    LLM_TEMPERATURE: float = float(
        os.getenv("LLM_TEMPERATURE", "0.2")
    )

    LLM_TOP_P: float = float(
        os.getenv("LLM_TOP_P", "0.8")
    )

    LLM_TOP_K: int = int(
        os.getenv("LLM_TOP_K", "40")
    )

    LLM_NUM_PREDICT: int = int(
        os.getenv("LLM_NUM_PREDICT", "500")
    )

# Create settings instance outside the class
settings = Settings()
