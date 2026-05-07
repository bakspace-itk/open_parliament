from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.ai.translator import translate_paragraph
from app.db import get_db
from app.models import Law, Paragraph

router = APIRouter(prefix="/laws", tags=["laws"])


@router.get("")
def list_laws(db: Session = Depends(get_db)):
    laws = db.scalars(select(Law).order_by(Law.title)).all()
    return [
        {"id": law.id, "slug": law.slug, "title": law.title, "version": law.source_version}
        for law in laws
    ]


@router.get("/{slug}")
def get_law(slug: str, db: Session = Depends(get_db)):
    law = db.scalar(select(Law).where(Law.slug == slug))
    if not law:
        raise HTTPException(404, "law not found")
    return {
        "id": law.id,
        "slug": law.slug,
        "title": law.title,
        "source_url": law.source_url,
        "source_version": law.source_version,
        "paragraphs": [
            {
                "id": p.id,
                "anchor": p.anchor,
                "chapter": p.chapter,
                "heading": p.heading,
                "text": p.text,
            }
            for p in law.paragraphs
        ],
    }


@router.get("/{slug}/{anchor}")
def get_paragraph(slug: str, anchor: str, db: Session = Depends(get_db)):
    para = db.scalar(
        select(Paragraph).join(Law).where(Law.slug == slug, Paragraph.anchor == anchor)
    )
    if not para:
        raise HTTPException(404, "paragraph not found")
    return {
        "id": para.id,
        "anchor": para.anchor,
        "chapter": para.chapter,
        "heading": para.heading,
        "text": para.text,
    }


@router.post("/{slug}/{anchor}/translate")
def translate(slug: str, anchor: str, db: Session = Depends(get_db)):
    para = db.scalar(
        select(Paragraph).join(Law).where(Law.slug == slug, Paragraph.anchor == anchor)
    )
    if not para:
        raise HTTPException(404, "paragraph not found")
    return translate_paragraph(para, db)
