
import asyncio

from app.services.document_service import document_service


async def test():
    print("Testing Document Service...")

    try:
        result = await document_service.process_pdf("sample.pdf")

        print("\nSUCCESS: PDF processed!")

        print("Document ID:", result["document_id"])
        print("Total Chunks:", result["total_chunks"])
        print("Message:", result["message"])

    except Exception as error:
        print(f"\nFAILED: {error}")


if __name__ == "__main__":
    asyncio.run(test())
