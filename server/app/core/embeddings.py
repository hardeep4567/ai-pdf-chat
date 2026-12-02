
import httpx

from app.core.config import settings


class EmbeddingClient:
    """Client for generating text embeddings using Ollama."""

    def __init__(self) -> None:
        self.base_url = settings.OLLAMA_BASE_URL.rstrip("/")
        self.model = settings.EMBEDDING_MODEL
        self.timeout = httpx.Timeout(120.0)

    async def generate_embedding(self, text: str) -> list[float]:
        """Convert text into a numerical vector."""

        payload = {
            "model": self.model,
            "input": text,
        }

        try:
            async with httpx.AsyncClient(
                timeout=self.timeout
            ) as client:

                response = await client.post(
                    f"{self.base_url}/api/embed",
                    json=payload,
                )

                response.raise_for_status()

                result = response.json()
                return result["embeddings"][0]

        except httpx.TimeoutException as exc:
            raise RuntimeError(
                "Ollama embedding request timed out."
            ) from exc

        except httpx.HTTPError as exc:
            raise RuntimeError(
                f"Ollama embedding request failed: {exc}"
            ) from exc


embedding_client = EmbeddingClient()
