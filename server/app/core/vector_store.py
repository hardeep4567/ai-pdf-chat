
import chromadb

from app.core.config import settings


class VectorStore:
    """Store and search document embeddings using ChromaDB."""

    def __init__(self) -> None:
        self.client = chromadb.PersistentClient(
            path=settings.CHROMA_DB_PATH
        )

        self.collection = self.client.get_or_create_collection(
            name="documents"
        )

    def add_documents(
        self,
        chunks: list[str],
        embeddings: list[list[float]],
        document_id: str,
    ) -> None:
        """Store text chunks and their embeddings."""

        ids = [
            f"{document_id}_{i}"
            for i in range(len(chunks))
        ]

        self.collection.upsert(
            ids=ids,
            documents=chunks,
            embeddings=embeddings,
            metadatas=[
                {"document_id": document_id}
                for _ in chunks
            ],
        )

    def search(
        self,
        query_embedding: list[float],
        n_results: int = 5,
        document_id: str | None = None,
    ) -> list[str]:
        """Find relevant text chunks from a document."""

        query_args = {
            "query_embeddings": [query_embedding],
            "n_results": n_results,
        }

        if document_id:
            query_args["where"] = {
                "document_id": document_id
            }

        results = self.collection.query(**query_args)

        documents = results.get("documents", [])

        return documents[0] if documents else []

    def delete_document(self, document_id: str) -> None:
        """Remove all stored chunks for a document."""

        self.collection.delete(
            where={"document_id": document_id}
        )


vector_store = VectorStore()
