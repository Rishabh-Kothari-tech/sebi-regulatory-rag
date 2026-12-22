"""Call Gemini, retrying temporary server errors and then falling back to a second model."""

import logging
import os
import time
from collections.abc import Callable
from dataclasses import dataclass

from google import genai
from google.genai import errors

from .config import Settings

logger = logging.getLogger(__name__)


class GenerationUnavailableError(RuntimeError):
    """Every configured model kept returning server errors."""


@dataclass(frozen=True)
class Generation:
    text: str
    model: str


def create_client() -> genai.Client:
    """Create a client from GEMINI_API_KEY. The key is never logged or stored."""
    api_key = os.environ.get("GEMINI_API_KEY", "").strip()
    if not api_key:
        raise RuntimeError("Set the GEMINI_API_KEY environment variable first.")
    return genai.Client(api_key=api_key)


def generate(
    client, prompt: str, settings: Settings, sleep: Callable[[float], None] = time.sleep
) -> Generation:
    """Return the first successful response.

    Only 5xx errors are retried. A 4xx error, such as an invalid key, is raised at once
    because repeating the same request cannot fix it.
    """
    for model in (settings.gemini_model, settings.fallback_model):
        for attempt in range(settings.max_attempts):
            try:
                response = client.models.generate_content(model=model, contents=prompt)
            except errors.ServerError as error:
                logger.warning("%s attempt %d failed: %s", model, attempt + 1, error.code)
                if attempt + 1 < settings.max_attempts:
                    sleep(settings.retry_base_seconds * 2**attempt)
                continue
            if not response.text:
                raise RuntimeError(f"{model} returned no text; the response may have been blocked.")
            return Generation(response.text, model)
    raise GenerationUnavailableError("All models are unavailable. Try again later.")
