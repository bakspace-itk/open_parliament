"""Verify the Navigator stub backend (Jaccard keyword overlap)."""

import pytest
from sqlalchemy import create_engine, select
from sqlalchemy.orm import Session

from app.ai.navigator import navigate
from app.db import Base
from app.models import AuditEntry, Law, Paragraph


@pytest.fixture
def db():
    engine = create_engine("sqlite:///:memory:", future=True)
    Base.metadata.create_all(engine)
    with Session(engine) as session:
        law = Law(slug="bek", title="Bek", source_url="x", source_version="v1")
        session.add(law)
        session.flush()
        session.add_all([
            Paragraph(law_id=law.id, anchor="p1", chapter="Kap 1",
                      heading="Fravær", text="Eleverne skal møde til undervisningen.", order=1),
            Paragraph(law_id=law.id, anchor="p2", chapter="Kap 1",
                      heading="Karakter", text="Karakterskalaen er fastsat særskilt.", order=2),
            Paragraph(law_id=law.id, anchor="p3", chapter="Kap 2",
                      heading="Fravær", text="Institutionen kan sanktionere fravær.", order=3),
        ])
        session.commit()
        yield session


def test_keywords_in_intent_match_paragraphs(db):
    results = navigate("Jeg vil ændre fraværsreglerne", "bek", db)
    anchors = [r["anchor"] for r in results]
    # p1 and p3 talk about fravær / undervisning; p2 about karakter
    assert "p1" in anchors or "p3" in anchors
    # Most-relevant first
    assert results[0]["score"] >= results[-1]["score"]


def test_unrelated_intent_returns_empty(db):
    results = navigate("flyvemaskiner trafiklys orkideer", "bek", db)
    assert results == []


def test_each_call_writes_audit_entry(db):
    navigate("fravær", "bek", db, user_pseudonym="elev_x")
    audits = db.scalars(select(AuditEntry).where(AuditEntry.role == "navigator")).all()
    assert len(audits) == 1
    assert audits[0].prompt_version == "navigator_v1"
    assert audits[0].user_pseudonym == "elev_x"
    assert audits[0].input_text == "fravær"


def test_unknown_law_slug_returns_empty(db):
    results = navigate("fravær", "no-such-law", db)
    assert results == []
