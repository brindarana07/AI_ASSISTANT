import os
import logging

import httpx
from google import genai
from google.genai import errors

from config import Config

logger = logging.getLogger(__name__)

class AIServiceError(Exception):
    """Safe API-facing error that can be shown to a user."""

    def __init__(self, message: str, status_code: int = 502):
        super().__init__(message)
        self.status_code = status_code


def _remove_unavailable_local_proxy() -> None:
    """Avoid a known unusable localhost proxy injected by some dev environments.

    A real corporate proxy is left untouched. Only the unavailable loopback port
    used by the local sandbox is removed so the Gemini SDK can reach Google.
    """
    for variable in ("HTTP_PROXY", "HTTPS_PROXY", "ALL_PROXY", "http_proxy", "https_proxy", "all_proxy"):
        value = os.environ.get(variable, "")
        if "127.0.0.1:9" in value or "localhost:9" in value:
            os.environ.pop(variable, None)


def generate_content(prompt: str) -> str:
    if Config.DEBUG:
        return f"(mock) Generated content for prompt: {prompt[:400]}"

    if Config.AI_PROVIDER == "groq":
        return _generate_groq_content(prompt)
    if Config.AI_PROVIDER != "gemini":
        raise AIServiceError("Unsupported AI_PROVIDER. Set it to 'gemini' or 'groq'.")

    return _generate_gemini_content(prompt)


def _generate_gemini_content(prompt: str) -> str:
    if not Config.GEMINI_API_KEY:
        raise AIServiceError("Gemini is not configured. Add GEMINI_API_KEY to backend/.env and restart the server.")

    try:
        _remove_unavailable_local_proxy()
        client = genai.Client(api_key=Config.GEMINI_API_KEY)
        response = client.models.generate_content(model=Config.GEMINI_MODEL, contents=prompt)
        text = (response.text or "").strip()
        if not text:
            raise AIServiceError("Gemini returned an empty response. Please try again.")
        return text
    except errors.ServerError as error:
        status = getattr(error, "code", None)
        if status == 503:
            logger.warning("Gemini is temporarily unavailable (HTTP %s).", status)
            raise AIServiceError(
                "Gemini is temporarily overloaded. Please wait a minute and try again. "
                "If this continues, configure another supported model in backend/.env.",
                status_code=503,
            ) from error
        logger.warning("Gemini returned a server error (HTTP %s).", status)
        raise AIServiceError(
            "Gemini is temporarily unavailable. Please try again shortly."
        ) from error
    except errors.ClientError as error:
        status = getattr(error, "code", None)
        if status in (401, 403):
            raise AIServiceError("Gemini rejected the API key. Check GEMINI_API_KEY in backend/.env.") from error
        if status == 429:
            raise AIServiceError("Gemini's free-tier rate limit was reached. Please wait a moment and try again.") from error
        raise AIServiceError("Gemini could not process that request. Please try again shortly.") from error
    except (TimeoutError, ConnectionError, httpx.RequestError) as error:
        raise AIServiceError("Could not reach Gemini. Check your internet connection and try again.") from error
    except AIServiceError:
        raise
    except Exception as error:
        # Keep detailed diagnostics in the server log; never return provider internals to the browser.
        logger.exception("Unexpected Gemini SDK failure: %s", type(error).__name__)
        raise AIServiceError("An unexpected Gemini error occurred. Please try again.") from error


def _generate_groq_content(prompt: str) -> str:
    if not Config.GROQ_API_KEY:
        raise AIServiceError("Groq is not configured. Add GROQ_API_KEY to backend/.env and restart the server.")

    try:
        _remove_unavailable_local_proxy()
        response = httpx.post(
            "https://api.groq.com/openai/v1/chat/completions",
            headers={"Authorization": f"Bearer {Config.GROQ_API_KEY}"},
            json={
                "model": Config.GROQ_MODEL,
                "messages": [{"role": "user", "content": prompt}],
            },
            timeout=60.0,
        )
        response.raise_for_status()
    except httpx.HTTPStatusError as error:
        status = error.response.status_code
        logger.warning("Groq API returned HTTP %s.", status)
        if status in (401, 403):
            raise AIServiceError("Groq rejected the API key. Check GROQ_API_KEY in backend/.env.") from error
        if status == 429:
            raise AIServiceError(
                "Groq's rate limit was reached. Please wait and try again.",
                status_code=429,
            ) from error
        if status == 503:
            raise AIServiceError(
                "Groq is temporarily unavailable. Please wait a moment and try again.",
                status_code=503,
            ) from error
        raise AIServiceError(
            "Groq could not process the request. Check that GROQ_MODEL is available to your account."
        ) from error
    except httpx.RequestError as error:
        raise AIServiceError("Could not reach Groq. Check your internet connection and try again.") from error

    try:
        choices = response.json().get("choices", [])
        text = choices[0]["message"]["content"].strip()
    except (AttributeError, IndexError, KeyError, TypeError, ValueError) as error:
        logger.warning("Groq returned an invalid or empty completion response.")
        raise AIServiceError("Groq returned an empty response. Please try again.") from error
    if not text:
        raise AIServiceError("Groq returned an empty response. Please try again.")
    return text
