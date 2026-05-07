from fastapi import APIRouter, Depends
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from app.ai.navigator import navigate
from app.db import get_db

router = APIRouter(prefix="/navigator", tags=["navigator"])


class NavigateIn(BaseModel):
    law_slug: str
    intent: str = Field(min_length=5)
    user_pseudonym: str | None = None


@router.post("/search")
def navigator_search(body: NavigateIn, db: Session = Depends(get_db)):
    results = navigate(
        intent=body.intent,
        law_slug=body.law_slug,
        db=db,
        user_pseudonym=body.user_pseudonym,
    )
    return {"results": results}
