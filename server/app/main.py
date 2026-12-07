
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api.routes import auth, chat, documents
from app.core.config import settings
from app.core.database import create_tables
from app.services.auth_service import validate_auth_settings


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Manage application startup and shutdown events."""

    validate_auth_settings()
    create_tables()

    yield

    # Shutdown
    # Add resource cleanup here if required.


app = FastAPI(
    title="AI PDF Chatbot API",
    description=(
        "An AI-powered PDF chatbot built with FastAPI, "
        "Ollama, RAG, ChromaDB, and MySQL."
    ),
    version="1.0.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.FRONTEND_ORIGINS,
    allow_credentials=True,
    allow_methods=["GET", "POST", "DELETE"],
    allow_headers=["Authorization", "Content-Type"],
)


@app.get("/", tags=["Health"])
async def health_check():
    """Check whether the API is running."""

    return {
        "status": "success",
        "message": "AI PDF Chatbot API is running."
    }


app.include_router(documents.router, prefix="/api/v1")
app.include_router(chat.router, prefix="/api/v1")
app.include_router(auth.router, prefix="/api/v1")
