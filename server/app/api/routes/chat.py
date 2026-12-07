from fastapi import APIRouter, Depends, HTTPException, Response, status
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session

from app.api.dependencies import get_current_user
from app.core.database import get_db
from app.models.chat import Chat
from app.models.document import Document
from app.models.user import User
from app.schemas.chat import ChatHistoryItem, ChatRequest, ChatResponse
from app.services.chat_service import chat_service


router = APIRouter(prefix="/chat", tags=["Chat"])


@router.post("/")
async def chat_with_document(
    request: ChatRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> ChatResponse:
    """Answer a question using the selected PDF and save the exchange."""

    document = (
        db.query(Document)
        .filter(
            Document.document_id == request.document_id,
            Document.user_id == current_user.id,
        )
        .first()
    )
    if document is None:
        raise HTTPException(status_code=404, detail="Document not found.")

    try:
        answer = await chat_service.chat(
            question=request.question,
            document_id=request.document_id,
        )
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    except RuntimeError as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc

    chat = Chat(
        document_id=request.document_id,
        question=request.question,
        answer=answer,
    )
    db.add(chat)

    try:
        db.commit()
        db.refresh(chat)
    except SQLAlchemyError as exc:
        db.rollback()
        raise HTTPException(
            status_code=500,
            detail="The answer was generated, but chat history could not be saved.",
        ) from exc

    return chat


@router.get("/history", response_model=list[ChatHistoryItem])
def get_user_chat_history(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> list[ChatHistoryItem]:
    """Return chat exchanges for all of the current user's documents."""

    rows = (
        db.query(Chat, Document.filename)
        .join(Document, Chat.document_id == Document.document_id)
        .filter(Document.user_id == current_user.id)
        .order_by(Chat.created_at.desc(), Chat.id.desc())
        .all()
    )
    return [
        ChatHistoryItem(
            id=chat.id,
            document_id=chat.document_id,
            document_name=filename,
            question=chat.question,
            answer=chat.answer,
            created_at=chat.created_at,
        )
        for chat, filename in rows
    ]


@router.delete(
    "/history/{chat_id}",
    status_code=status.HTTP_204_NO_CONTENT,
)
def delete_chat_history_entry(
    chat_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> Response:
    """Delete one chat exchange belonging to the current user."""

    chat = (
        db.query(Chat)
        .join(Document, Chat.document_id == Document.document_id)
        .filter(
            Chat.id == chat_id,
            Document.user_id == current_user.id,
        )
        .first()
    )
    if chat is None:
        raise HTTPException(status_code=404, detail="Chat history not found.")

    try:
        db.delete(chat)
        db.commit()
    except SQLAlchemyError as exc:
        db.rollback()
        raise HTTPException(
            status_code=500,
            detail="Could not delete the chat history.",
        ) from exc

    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.get("/{document_id}", response_model=list[ChatResponse])
def get_chat_history(
    document_id: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> list[Chat]:
    """Return saved chat exchanges for a document, oldest first."""

    document_exists = (
        db.query(Document.document_id)
        .filter(
            Document.document_id == document_id,
            Document.user_id == current_user.id,
        )
        .first()
    )
    if document_exists is None:
        raise HTTPException(status_code=404, detail="Document not found.")

    return (
        db.query(Chat)
        .filter(Chat.document_id == document_id)
        .order_by(Chat.created_at.asc(), Chat.id.asc())
        .all()
    )
