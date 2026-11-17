import hashlib
import logging
import time

from config.settings import settings

logger = logging.getLogger(__name__)


class TTLCache:
    def __init__(self, ttl: int | None = None, maxsize: int | None = None):
        self._ttl = settings.cache_ttl if ttl is None else ttl
        self._maxsize = settings.cache_maxsize if maxsize is None else maxsize
        self._store: dict[str, tuple[str, float]] = {}

    def _make_key(self, text: str, model: str = "", temperature: float = 0.0) -> str:
        raw = f"{settings.llm_model}|{settings.llm_temperature}|summarize:{text}"
        return hashlib.sha256(raw.encode()).hexdigest()

    def get(self, text: str) -> str | None:
        key = self._make_key(text)
        entry = self._store.get(key)
        if entry is None:
            logger.debug("Cache miss for key=%s", key[:16])
            return None
        value, expires_at = entry
        if time.time() > expires_at:
            logger.debug("Cache expired for key=%s", key[:16])
            del self._store[key]
            return None
        logger.debug("Cache hit for key=%s", key[:16])
        return value

    def set(self, text: str, value: str) -> None:
        if self._maxsize and len(self._store) >= self._maxsize:
            oldest_key = min(self._store, key=lambda k: self._store[k][1])
            del self._store[oldest_key]
            logger.debug("Cache size limit reached, evicted oldest entry")
        key = self._make_key(text)
        expires_at = time.time() + self._ttl
        self._store[key] = (value, expires_at)
        logger.debug("Cache set for key=%s, ttl=%ds", key[:16], self._ttl)

    def clear(self) -> None:
        self._store.clear()