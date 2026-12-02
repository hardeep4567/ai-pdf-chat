
import httpx

from app.core.config import settings


class OllamaClient:
    """Client for communicating with the local Ollama server."""

    def __init__(self) -> None:
        self.base_url = settings.OLLAMA_BASE_URL.strip("/")
        self.timeout = httpx.Timeout(120.0)
    """bool becuae on ly return true or flase"""
    async def check_connection(self) -> bool:
        """Check whether the Ollama server is reachable."""
        try:
            async with httpx.AsyncClient(timeout=10.0) as client:
                response = await client.get(
                    f"{self.base_url}/api/tags"
                )
                response.raise_for_status()
                return True

        except httpx.HTTPError:
            return False

    async def generate(
        self,
        prompt: str,
        system_prompt: str | None = None
    ) -> str:
        """Generate an AI response using Ollama."""

        payload = {
            "model": settings.LLM_MODEL,
            "prompt": prompt,
            "stream": False,
        }

        if system_prompt:
            payload["system"] = system_prompt

        try:
            async with httpx.AsyncClient(
                timeout=self.timeout
            ) as client:

                response = await client.post(
                    f"{self.base_url}/api/generate",
                    json=payload,
                )

                response.raise_for_status()

                result = response.json()
                return result.get("response", "")

        except httpx.TimeoutException as exc:
            raise RuntimeError(
                "Ollama request timed out."
            ) from exc

        except httpx.HTTPError as exc:
            raise RuntimeError(
                f"Ollama API request failed: {exc}"
            ) from exc


ollama_client = OllamaClient()
