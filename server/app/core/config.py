
import os
from dotenv import load_dotenv

load_dotenv()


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


# Create settings instance outside the class
settings = Settings()
