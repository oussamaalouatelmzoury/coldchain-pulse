import math
from typing import Literal

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field

from app.core.config import settings
from app.db import Session
from app.deps import Operator, require_operator
from app.services import assistant, llm
from app.services.assistant_tools import SPECS, make_tools
from app.services.rate_limit import limits

router = APIRouter(
    prefix="/assistant", tags=["assistant"], dependencies=[Depends(require_operator)]
)


async def assistant_quota(user: Operator) -> None:
    wait = limits.check(user["sub"])
    if wait:
        seconds = math.ceil(wait)
        when = f"{seconds} s" if seconds < 120 else f"{math.ceil(seconds / 60)} min"
        raise HTTPException(
            429,
            f"Too many questions. Try again in {when}.",
            headers={"Retry-After": str(seconds)},
        )


class Turn(BaseModel):
    role: Literal["user", "assistant"]
    content: str = Field(max_length=4000)


class AskIn(BaseModel):
    question: str = Field(min_length=1, max_length=500)
    history: list[Turn] = Field(default_factory=list, max_length=10)


@router.post("/ask", dependencies=[Depends(assistant_quota)])
async def ask_assistant(body: AskIn, s: Session):
    """Answer a question about the fleet using read-only tools over the live data."""
    if not settings.llm_api_key:
        raise HTTPException(503, "The assistant is not configured: set LLM_API_KEY.")
    try:
        return await assistant.ask(
            body.question,
            llm.chat,
            make_tools(s),
            SPECS,
            [t.model_dump() for t in body.history],
        )
    except llm.LLMError as e:
        raise HTTPException(502, str(e)) from e
