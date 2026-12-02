
from app.core.vector_store import vector_store


def test():
    print("Testing ChromaDB Vector Store...")

    try:
        chunks = [
            "RAG stands for Retrieval Augmented Generation.",
            "Python is a popular programming language.",
            "ChromaDB is a vector database.",
        ]

        embeddings = [
            [0.1, 0.2, 0.3],
            [0.4, 0.5, 0.6],
            [0.7, 0.8, 0.9],
        ]

        vector_store.add_documents(
            chunks=chunks,
            embeddings=embeddings,
            document_id="test_document",
        )

        print("SUCCESS: Documents stored!")

        results = vector_store.search(
            query_embedding=[0.1, 0.2, 0.3],
            n_results=2,
        )

        print("\nSearch Results:")

        for result in results:
            print("-", result)

        print("\nSUCCESS: Vector search working!")

    except Exception as error:
        print(f"\nFAILED: {error}")


if __name__ == "__main__":
    test()
