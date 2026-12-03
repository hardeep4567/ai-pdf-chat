
from datetime import datetime
from pydantic import BaseModel, ConfigDict, Field


class ChatRequest(BaseModel):
    question: str = Field(
        ...,
        min_length=1,
        description="Question about the uploaded PDF"
    )
    document_id: str


class ChatResponse(BaseModel):
    id: int
    document_id: str
    question: str
    answer: str
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)


class ChatHistoryItem(ChatResponse):
    document_name: str
