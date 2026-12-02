
from fastapi import FastAPI

app = FastAPI(
    title="AI PDF Chat API",
    description="Chat with your PDF documents using RAG and Ollama",
    version="1.0.0"
)

@app.get("/")
def home():
    return {
        "message": "Welcome to AI PDF Chat API",
        "status": "Running"
    }
