
from pathlib import Path

from pypdf import PdfReader


class PDFParser:
    """Extract text from PDF files."""

    def extract_text(self, file_path: str) -> str:
        """Read a PDF and return its extracted text."""

        path = Path(file_path)

        if not path.exists():
            raise FileNotFoundError(
                f"PDF file not found: {file_path}"
            )

        if path.suffix.lower() != ".pdf":
            raise ValueError("Only PDF files are supported.")

        reader = PdfReader(str(path))

        extracted_text = []

        for page in reader.pages:
            text = page.extract_text()

            if text:
                extracted_text.append(text)

        return "\n\n".join(extracted_text)


pdf_parser = PDFParser()
