
import uuid

from app.core.pdf_parser import pdf_parser
from app.core.chunking import text_chunker
from app.core.embeddings import embedding_client
from app.core.vector_store import vector_store


class DocumentService:
    """Handle PDF processing and document storage."""

    async def process_pdf(self, file_path: str) -> dict:
        """Extract, chunk, embed, and store PDF content."""

        # Step 1: Extract text from PDF
        text = pdf_parser.extract_text(file_path)

        if not text.strip():
            raise ValueError("No text found in PDF.")

        # Step 2: Split text into chunks
        chunks = text_chunker.split_text(text)

        if not chunks:
            raise ValueError("No chunks generated from PDF.")

        # Step 3: Generate embeddings
        embeddings = []

        for chunk in chunks:
            embedding = await embedding_client.generate_embedding(chunk)
            embeddings.append(embedding)

        # Step 4: Generate unique document ID
        document_id = str(uuid.uuid4())

        # Step 5: Store chunks and embeddings in ChromaDB
        vector_store.add_documents(
            chunks=chunks,
            embeddings=embeddings,
            document_id=document_id,
        )

        # Step 6: Return document information
        return {
            "document_id": document_id,
            "total_chunks": len(chunks),
            "message": "PDF processed successfully.",
        }


# Create service instance
document_service = DocumentService()
