
import asyncio

from app.services.retrieval_service import retrieval_service


async def test():
    print("Testing Retrieval Service...")

    try:
        query = "What is RAG?"

        results = await retrieval_service.retrieve(
            query=query,
            n_results=5,
        )

        print("\nSUCCESS: Retrieval completed!")

        print("\nSearch Query:", query)
        print("Total Results:", len(results))

        for index, result in enumerate(results, start=1):
            print(f"\nResult {index}:")
            print(result)

    except Exception as error:
        print(f"\nFAILED: {error}")


if __name__ == "__main__":
    asyncio.run(test())
