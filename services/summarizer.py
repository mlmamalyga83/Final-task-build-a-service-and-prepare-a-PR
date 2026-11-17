import logging
from dataclasses import dataclass

from config.settings import settings
from llm.client import LLMError, call_llm
from llm.prompts import build_prompt
from services.cache import TTLCache

logger = logging.getLogger(__name__)

FALLBACK_RESPONSE = "Сервис временно недоступен. Пожалуйста, попробуйте позже."


@dataclass
class ProcessResult:
    summary: str
    model: str
    cached: bool
    is_fallback: bool

    def to_dict(self) -> dict:
        return {
            "summary": self.summary,
            "model": self.model,
            "cached": self.cached,
        }


class Summarizer:
    def __init__(self, cache: TTLCache | None = None):
        self._cache = cache

    def process(self, text: str) -> dict:
        logger.info("Processing request, text length=%d", len(text))

        if self._cache:
            cached = self._cache.get(text)
            if cached is not None:
                logger.info("Cache hit, returning cached result")
                return ProcessResult(
                    summary=cached,
                    model=settings.llm_model,
                    cached=True,
                    is_fallback=False,
                ).to_dict()

            logger.info("Cache miss, will call LLM")

        messages = build_prompt(text)
        logger.debug("Prompt built (size=%d chars)", len(str(messages)))

        try:
            response_text = call_llm(messages)
        except LLMError as e:
            logger.error("LLM call failed: %s", e)
            response_text = FALLBACK_RESPONSE

        cleaned = self._post_process(response_text)

        if cleaned == FALLBACK_RESPONSE:
            logger.info("Response is fallback")
            result = ProcessResult(
                summary=cleaned,
                model="fallback",
                cached=False,
                is_fallback=True,
            )
        else:
            logger.info("Response ready, length=%d", len(cleaned))
            if self._cache:
                self._cache.set(text, cleaned)
            result = ProcessResult(
                summary=cleaned,
                model=settings.llm_model,
                cached=False,
                is_fallback=False,
            )

        return result.to_dict()

    def _post_process(self, text: str) -> str:
        text = text.strip()
        return text