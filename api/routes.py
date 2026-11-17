import logging

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field, field_validator

from services.summarizer import Summarizer

logger = logging.getLogger(__name__)

router = APIRouter()


class ProcessRequest(BaseModel):
    text: str = Field(..., min_length=1, max_length=10000, description="Текст для суммаризации")

    @field_validator("text")
    @classmethod
    def not_blank(cls, v: str) -> str:
        stripped = v.strip()
        if not stripped:
            raise ValueError("text must not be empty or contain only spaces")
        return stripped


class ProcessResponse(BaseModel):
    summary: str
    model: str
    cached: bool


_summarizer: Summarizer | None = None


def init_routes(summarizer: Summarizer) -> None:
    global _summarizer
    _summarizer = summarizer


@router.post("/process", response_model=ProcessResponse)
def process(request: ProcessRequest):
    if _summarizer is None:
        raise HTTPException(status_code=503, detail="Summarizer not initialized")
    try:
        return _summarizer.process(request.text)
    except HTTPException:
        raise
    except Exception:
        logger.exception("Unexpected error processing request")
        raise HTTPException(status_code=500, detail="Internal server error")