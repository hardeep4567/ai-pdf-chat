
from datetime import datetime
from pydantic import BaseModel, ConfigDict


class DocumentUploadResponse(BaseModel):
    document_id: str
    total_chunks: int
    message: str


class DocumentSummary(BaseModel):
    id: int
    document_id: str
    filename: str
    uploaded_at: datetime

    model_config = ConfigDict(from_attributes=True)


class DocumentResponse(BaseModel):
    id: int
    document_id: str
    filename: str
    file_path: str
    uploaded_at: datetime

    model_config = ConfigDict(from_attributes=True)
