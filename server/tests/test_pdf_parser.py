
from app.core.pdf_parser import pdf_parser


def test():
    print("Testing PDF Parser...")

    try:
        file_path = "sample.pdf"

        text = pdf_parser.extract_text(file_path)

        print("\nSUCCESS: PDF text extracted!")

        print("\nExtracted Text:")
        print(text[:500])

        print("\nTotal Characters:", len(text))

    except Exception as error:
        print(f"\nFAILED: {error}")


if __name__ == "__main__":
    test()
