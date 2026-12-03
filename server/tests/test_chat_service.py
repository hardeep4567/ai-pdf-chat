
import asyncio

from app.services.chat_service import chat_service


async def test():
    print("Testing Chat Service...")

    try:
        question = "What is RAG?"

        answer = await chat_service.chat(
            question=question,
        )

        print("\nSUCCESS: Chat Service working!")

        print("\nQuestion:")
        print(question)

        print("\nAI Answer:")
        print(answer)

    except Exception as error:
        print(f"\nFAILED: {error}")


if __name__ == "__main__":
    asyncio.run(test())
