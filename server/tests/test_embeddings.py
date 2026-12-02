
import asyncio

from app.core.embeddings import embedding_client


async def test():
    print("Testing Ollama Embeddings...")

    try:
        text = "RAG stands for Retrieval Augmented Generation."

        embedding = await embedding_client.generate_embedding(text)

        print("\nSUCCESS: Embedding generated!")
        print("Vector dimensions:", len(embedding))
        print("First 5 values:", embedding[:5])

    except RuntimeError as error:
        print(f"\nFAILED: {error}")


if __name__ == "__main__":
    asyncio.run(test())
