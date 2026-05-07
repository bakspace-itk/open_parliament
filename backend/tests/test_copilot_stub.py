"""Verify the Co-pilot stub backend without any network calls."""

import pytest
from sqlalchemy import create_engine, select
from sqlalchemy.orm import Session

from app.ai.copilot import copilot_turn
from app.db import Base
from app.models import AuditEntry


@pytest.fixture
def db():
    engine = create_engine("sqlite:///:memory:", future=True)
    Base.metadata.create_all(engine)
    with Session(engine) as session:
        yield session


def _turn(db, history, anchor="p3-stk2"):
    return copilot_turn(
        history=history,
        paragraph_anchor=anchor,
        paragraph_text="§ 3, stk. 2. Institutionen tilrettelægger grundforløbet ...",
        db=db,
        user_pseudonym="elev_anna",
    )


def test_first_turn_asks_about_need(db):
    out = _turn(db, history=[])
    assert out["state"] == "asking"
    assert "behov" in out["message"].lower() or "problem" in out["message"].lower()


def test_three_questions_then_draft(db):
    history = []
    for i, answer in enumerate(["Jeg synes fraværsreglerne er for stramme",
                                "Elever, lærere, forældre",
                                "Maks 15% fravær uden sanktion"]):
        out = _turn(db, history)
        assert out["state"] == "asking", f"turn {i+1} should be asking, got {out['state']}"
        history.append({"role": "assistant", "content": out["message"]})
        history.append({"role": "user", "content": answer})

    final = _turn(db, history)
    assert final["state"] == "drafting"
    draft = final["draft"]
    assert "[STUB]" in draft["rationale"]
    assert "p3-stk2" in draft["proposed_text"]
    assert draft["affected_groups"]
    assert draft["minority_warnings"]


def test_each_turn_writes_audit_entry(db):
    _turn(db, history=[])
    _turn(db, history=[
        {"role": "assistant", "content": "spørgsmål"},
        {"role": "user", "content": "svar 1"},
    ])
    audits = db.scalars(select(AuditEntry).where(AuditEntry.role == "copilot")).all()
    assert len(audits) == 2
    assert all(a.prompt_version == "copilot_v1" for a in audits)
    assert all(a.principles_version for a in audits)
    assert all(a.references == '["p3-stk2"]' for a in audits)


def test_max_turns_forces_draft(db):
    history = []
    for i in range(5):
        history.append({"role": "assistant", "content": f"q{i}"})
        history.append({"role": "user", "content": f"a{i}"})
    out = _turn(db, history)
    assert out["state"] == "drafting"
