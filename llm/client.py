import json
import logging
import time

import httpx

from config.settings import settings

logger = logging.getLogger(__name__)


class LLMError(Exception):
    pass


_client: httpx.Client | None = None


def _get_client() -> httpx.Client:
    global _client
    if _client is None:
        _client = httpx.Client(timeout=settings.llm_timeout)
    return _client


def _close_client() -> None:
    global _client
    if _client is not None:
        _client.close()
        _client = None


def call_llm(messages: list[dict]) -> str:
    headers = {
        "Authorization": f"Bearer {settings.llm_api_key}",
        "Content-Type": "application/json",
    }
    payload = {
        "model": settings.llm_model,
        "messages": messages,
        "max_tokens": settings.llm_max_tokens,
        "temperature": settings.llm_temperature,
    }

    last_error: Exception | None = None
    max_retries = 3

    for attempt in range(max_retries):
        try:
            client = _get_client()
            response = client.post(
                f"{settings.llm_base_url}/chat/completions",
                headers=headers,
                json=payload,
            )
            response.raise_for_status()
            try:
                data = response.json()
            except (json.JSONDecodeError, ValueError) as e:
                logger.error("Invalid JSON from LLM: %s", response.text[:500])
                raise LLMError(f"Invalid JSON response from LLM: {e}")

            try:
                content = data["choices"][0]["message"]["content"]
            except (KeyError, IndexError, TypeError) as e:
                logger.error("Unexpected LLM response format: %s", data)
                raise LLMError(f"Unexpected LLM response format: {e}")

            if not content or not content.strip():
                logger.warning("LLM returned empty content")
                raise LLMError("LLM returned empty content")

            return content.strip()

        except LLMError:
            raise

        except httpx.TimeoutException as e:
            logger.warning("LLM attempt %d/%d timed out", attempt + 1, max_retries)
            last_error = e
            if attempt < max_retries - 1:
                time.sleep(2 ** attempt)

        except httpx.HTTPStatusError as e:
            status = e.response.status_code
            if status in (429, 500, 502, 503):
                logger.warning("LLM attempt %d/%d HTTP %d", attempt + 1, max_retries, status)
                last_error = e
                if attempt < max_retries - 1:
                    time.sleep(2 ** attempt)
            else:
                logger.error("LLM returned HTTP %d: %s", status, e.response.text[:300])
                raise LLMError(f"LLM returned HTTP {status}")

        except httpx.RequestError as e:
            logger.warning("LLM attempt %d/%d network error: %s", attempt + 1, max_retries, e)
            last_error = e
            if attempt < max_retries - 1:
                time.sleep(2 ** attempt)

    logger.error("LLM request failed after %d attempts", max_retries)
    raise LLMError(f"LLM request failed after {max_retries} attempts: {last_error}")