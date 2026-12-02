
import asyncio

from app.core.ollama import ollama_client


async def test():

    # Test 1: Ollama connection
    print("Checking Ollama connection...")

    is_connected = await ollama_client.check_connection()

    if is_connected:
        print("SUCCESS: Ollama connected!")
    else:
        print("FAILED: Ollama server not reachable.")
        return

    # Test 2: Generate AI response
    print("\nTesting AI response generation...")

    try:
        response = await ollama_client.generate(
            prompt="Explain RAG in two simple sentences."
        )

        print("\nAI Response:")
        print(response)

        print("\nSUCCESS: Generate function working!")

    except RuntimeError as error:
        print(f"\nFAILED: {error}")


if __name__ == "__main__":
    asyncio.run(test())

