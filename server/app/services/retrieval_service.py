
from app.core.embeddings import embedding_client
from app.core.vector_store import vector_store


class RetrievalService:
    """Retrieve relevant document chunks using vector search."""

    async def retrieve(
        self,
        query: str,
        n_results: int = 5,
        document_id: str | None = None,
    ) -> list[str]:
        """Find relevant chunks for a user question."""

        if not query.strip():
            raise ValueError("Search query cannot be empty.")

        # Step 1: Generate query embedding
        query_embedding = await embedding_client.generate_embedding(
            query
        )

        # Step 2: Search relevant chunks in ChromaDB
        results = vector_store.search(
            query_embedding=query_embedding,
            n_results=n_results,
            document_id=document_id,
        )

        return results


retrieval_service = RetrievalService()
