import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI

from api.routes import init_routes, router
from config.settings import settings
from llm.client import _close_client
from services.cache import TTLCache
from services.summarizer import Summarizer

logging.basicConfig(
    level=getattr(logging, settings.log_level.upper(), logging.INFO),
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
    datefmt="%Y-%m-%d %H:%M:%S",
)

logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    logger.info("Starting LLM Summarizer service")
    if not settings.llm_api_key:
        logger.warning("LLM_API_KEY not set — service will run in fallback mode")
    cache = TTLCache()
    summarizer = Summarizer(cache=cache)
    init_routes(summarizer)
    logger.info("Service initialized, model=%s, cache_ttl=%ds", settings.llm_model, settings.cache_ttl)
    yield
    _close_client()
    logger.info("Shutting down LLM Summarizer service")


app = FastAPI(title="LLM Summarizer", version="1.0.0", lifespan=lifespan)
app.include_router(router)


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(
        "main:app",
        host=settings.host,
        port=settings.port,
        reload=settings.reload,
    )