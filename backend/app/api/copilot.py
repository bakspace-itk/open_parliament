from typing import Literal

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.ai.copilot import copilot_turn
from app.db import get_db
from app.models import Law, Paragraph

router = APIRouter(prefix="/copilot", tags=["copilot"])


class HistoryMessage(BaseModel):
    role: Literal["user", "assistant"]
    content: str


class TurnIn(BaseModel):
    law_slug: str
    paragraph_anchor: str
    history: list[HistoryMessage] = Field(default_factory=list)
    user_pseudonym: str | None = None


@router.post("/turn")
def copilot_turn_endpoint(body: TurnIn, db: Session = Depends(get_db)):
    para = db.scalar(
        select(Paragraph)
        .join(Law)
        .where(Law.slug == body.law_slug, Paragraph.anchor == body.paragraph_anchor)
    )
    if not para:
        raise HTTPException(404, "paragraph not found")

    return copilot_turn(
        history=[m.model_dump() for m in body.history],
        paragraph_anchor=para.anchor,
        paragraph_text=para.text,
        db=db,
        user_pseudonym=body.user_pseudonym,
    )
