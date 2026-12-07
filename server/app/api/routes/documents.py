
import logging
from pathlib import Path
from uuid import uuid4

from fastapi import (
    APIRouter,
    Depends,
    File,
    HTTPException,
    Response,
    UploadFile,
    status,
)
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session

from app.api.dependencies import get_current_user
from app.core.config import settings
from app.core.database import get_db
from app.core.vector_store import vector_store
from app.models.chat import Chat
from app.models.document import Document
from app.models.user import User
from app.schemas.document import DocumentSummary, DocumentUploadResponse
from app.services.document_service import document_service


router = APIRouter(prefix="/documents", tags=["Documents"])
logger = logging.getLogger(__name__)

UPLOAD_DIR = Path(settings.UPLOAD_DIR)
UPLOAD_DIR.mkdir(parents=True, exist_ok=True)


@router.post("/upload")
async def upload_document(
    file: UploadFile = File(...),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> DocumentUploadResponse:
    """Upload and process a PDF document."""

    file_path = None
    result = None
    persisted = False

    try:
        # Validate filename
        if not file.filename:
            raise HTTPException(
                status_code=400,
                detail="Filename is required.",
            )

        # Validate file extension
        if Path(file.filename).suffix.lower() != ".pdf":
            raise HTTPException(
                status_code=400,
                detail="Only PDF files are allowed.",
            )

        # Read uploaded file
        content = await file.read()

        if not content:
            raise HTTPException(
                status_code=400,
                detail="Uploaded PDF is empty.",
            )

        # Save PDF
        file_path = UPLOAD_DIR / f"{uuid4()}.pdf"
        file_path.write_bytes(content)

        # Process PDF
        result = await document_service.process_pdf(str(file_path))

        document = Document(
            document_id=result["document_id"],
            user_id=current_user.id,
            filename=file.filename,
            file_path=str(file_path),
        )
        db.add(document)
        db.commit()
        persisted = True

        return DocumentUploadResponse(**result)

    except HTTPException:
        raise

    except SQLAlchemyError as exc:
        db.rollback()
        raise HTTPException(
            status_code=500,
            detail="The PDF was processed, but its database record could not be saved.",
        ) from exc

    except FileNotFoundError as exc:
        raise HTTPException(
            status_code=404,
            detail="PDF file not found.",
        ) from exc

    except ValueError as exc:
        raise HTTPException(
            status_code=422,
            detail=str(exc),
        ) from exc

    except RuntimeError as exc:
        raise HTTPException(
            status_code=503,
            detail=str(exc),
        ) from exc

    except Exception as exc:
        print(f"PDF Upload Error: {exc}")

        raise HTTPException(
            status_code=500,
            detail="Something went wrong while processing the PDF.",
        ) from exc

    finally:
        await file.close()

        if not persisted:
            try:
                if result:
                    vector_store.delete_document(result["document_id"])
            finally:
                if file_path and file_path.exists():
                    file_path.unlink(missing_ok=True)


@router.get("/", response_model=list[DocumentSummary])
def list_documents(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> list[Document]:
    """Return saved documents, newest first."""

    return (
        db.query(Document)
        .filter(Document.user_id == current_user.id)
        .order_by(Document.uploaded_at.desc())
        .all()
    )


@router.delete(
    "/{document_id}",
    status_code=status.HTTP_204_NO_CONTENT,
)
def delete_document(
    document_id: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> Response:
    """Delete an owned document, its chat history, and stored PDF data."""

    document = (
        db.query(Document)
        .filter(
            Document.document_id == document_id,
            Document.user_id == current_user.id,
        )
        .first()
    )
    if document is None:
        raise HTTPException(status_code=404, detail="Document not found.")

    file_path = Path(document.file_path)
    try:
        db.query(Chat).filter(Chat.document_id == document_id).delete(
            synchronize_session=False
        )
        db.delete(document)
        db.commit()
    except SQLAlchemyError as exc:
        db.rollback()
        raise HTTPException(
            status_code=500,
            detail="Could not delete the document and its chat history.",
        ) from exc

    try:
        vector_store.delete_document(document_id)
        file_path.unlink(missing_ok=True)
    except OSError as exc:
        logger.exception(
            "Could not remove stored data for document %s",
            document_id,
        )
        raise HTTPException(
            status_code=500,
            detail=(
                "The document and chat history were deleted, but stored file "
                "or vector data could not be fully removed."
            ),
        ) from exc
    except Exception as exc:
        logger.exception("Could not remove vectors for document %s", document_id)
        raise HTTPException(
            status_code=500,
            detail=(
                "The document and chat history were deleted, but vector data "
                "could not be fully removed."
            ),
        ) from exc

    return Response(status_code=status.HTTP_204_NO_CONTENT)
