
from app.core.chunking import text_chunker


def test():
    print("Testing Text Chunker...")

    text = """
    Retrieval Augmented Generation (RAG) is an AI technique.
    It combines information retrieval with text generation.
    ChromaDB is used to store and search vector embeddings.
    Ollama allows us to run local AI models.
    """ * 20

    try:
        chunks = text_chunker.split_text(text)

        print("\nSUCCESS: Text chunked!")

        print("\nTotal Chunks:", len(chunks))

        for index, chunk in enumerate(chunks, start=1):
            print(f"\nChunk {index}:")
            print(chunk[:100])

        print("\nSUCCESS: Chunking test completed!")

    except Exception as error:
        print(f"\nFAILED: {error}")


if __name__ == "__main__":
    test()
