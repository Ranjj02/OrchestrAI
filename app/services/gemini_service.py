import os
from typing import Optional
from google import genai
from google.genai import errors
from app.config import settings


class GeminiService:
    """
    Reusable service wrapper for Google Gemini API using official google-genai SDK.
    Provides async content generation, client reuse, dynamic model resolution, and robust error handling.
    """

    def __init__(self, api_key: Optional[str] = None, model_name: Optional[str] = None):
        """
        Initialize GeminiService instance.

        Args:
            api_key: Optional Gemini API key override. If not provided, reads from environment / settings.
            model_name: Optional Gemini model name override. If not provided, reads from environment / settings.
        """
        self._api_key: Optional[str] = api_key or os.getenv("GEMINI_API_KEY") or settings.GEMINI_API_KEY
        self._model_name: str = model_name or os.getenv("MODEL_NAME") or settings.MODEL_NAME or "gemini-2.5-flash"
        self._client: Optional[genai.Client] = None

        if self._api_key:
            self._init_client()

    def _init_client(self) -> None:
        """
        Initialize the google.genai Client instance.
        """
        if not self._api_key:
            raise ValueError(
                "GEMINI_API_KEY environment variable is missing or empty. "
                "Please set GEMINI_API_KEY in your environment or .env file."
            )
        self._client = genai.Client(api_key=self._api_key)

    def _get_client(self) -> genai.Client:
        """
        Retrieve the initialized google.genai Client instance, initializing it lazily if needed.

        Returns:
            genai.Client: Initialized client instance.

        Raises:
            ValueError: If GEMINI_API_KEY is not configured.
        """
        if self._client is None:
            self._api_key = self._api_key or os.getenv("GEMINI_API_KEY") or settings.GEMINI_API_KEY
            self._model_name = os.getenv("MODEL_NAME") or settings.MODEL_NAME or "gemini-2.5-flash"
            self._init_client()
        return self._client

    async def generate_response(self, prompt: str) -> str:
        """
        Send prompt to Gemini API asynchronously and return generated text.

        Args:
            prompt (str): The prompt string to be submitted to Gemini.

        Returns:
            str: Generated text response from Gemini.

        Raises:
            ValueError: If prompt is empty or GEMINI_API_KEY is missing.
            RuntimeError: If Gemini API request fails or the configured model is not accessible.
        """
        if not prompt or not prompt.strip():
            raise ValueError("Prompt must be a non-empty string.")

        client = self._get_client()
        # Resolve model_name dynamically to support runtime environment changes
        current_model = os.getenv("MODEL_NAME") or self._model_name or settings.MODEL_NAME or "gemini-2.5-flash"

        try:
            response = await client.aio.models.generate_content(
                model=current_model,
                contents=prompt,
            )
            if hasattr(response, "text") and response.text is not None:
                return response.text
            else:
                raise RuntimeError("Gemini API returned an empty or invalid response.")
        except errors.APIError as e:
            error_code = getattr(e, "code", None)
            error_msg = str(e)
            if error_code == 404 or "404" in error_msg or "NOT_FOUND" in error_msg or "not found" in error_msg.lower():
                raise RuntimeError(
                    f"The configured Gemini model '{current_model}' is not accessible or does not exist. "
                    f"Please verify your MODEL_NAME environment variable. (Details: {getattr(e, 'message', error_msg)})"
                ) from e
            raise RuntimeError(f"Gemini API Error ({error_code or 'Unknown'}): {error_msg}") from e
        except Exception as e:
            if isinstance(e, (ValueError, RuntimeError)):
                raise
            raise RuntimeError(f"Failed to generate response from Gemini API: {str(e)}") from e


# Singleton instance for application-wide reuse
gemini_service = GeminiService()
