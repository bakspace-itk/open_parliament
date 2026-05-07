"""End-to-end tests of the proposal lifecycle API: create, comment, vote.

The Proposal model is M2M with Paragraph via ProposalAnchor — a single
proposal can touch multiple paragraphs (cross-cutting changes).
"""

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.db import Base, get_db
from app.main import app
from app.models import Law, Paragraph


@pytest.fixture
def client():
    engine = create_engine(
        "sqlite:///:memory:",
        future=True,
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    Base.metadata.create_all(engine)
    TestSession = sessionmaker(bind=engine, autoflush=False, autocommit=False, future=True)

    with TestSession() as db:
        law = Law(slug="test-bek", title="Testbek", source_url="x", source_version="v1")
        db.add(law)
        db.flush()
        for i, anchor in enumerate(["p1", "p2", "p3"], start=1):
            db.add(Paragraph(law_id=law.id, anchor=anchor, chapter="Kap 1",
                             heading=None, text=f"§ {i}. Test om fravær.", order=i))
        db.commit()

    def _override():
        with TestSession() as db:
            yield db

    app.dependency_overrides[get_db] = _override
    yield TestClient(app)
    app.dependency_overrides.clear()


def _create_proposal(client, *, anchors=None, **overrides):
    body = {
        "law_slug": "test-bek",
        "title": "Bedre fraværsregler for sårbare elever",
        "intent": "Fraværsreglerne presser elever med psykiske udfordringer for hårdt.",
        "rationale": "Jeg mener formuleringen er for upræcis og bør strammes med klare undtagelser.",
        "author_pseudonym": "elev_anna",
        "anchors": anchors or [
            {"paragraph_anchor": "p1", "proposed_text": "§ 1. Test (revideret).", "role": "primary"}
        ],
        "affected_groups": ["elever"],
    }
    body.update(overrides)
    return client.post("/proposals", json=body)


def test_rationale_must_be_substantive(client):
    r = _create_proposal(client, rationale="kort")
    assert r.status_code == 422


def test_must_have_exactly_one_primary_anchor(client):
    r = _create_proposal(client, anchors=[
        {"paragraph_anchor": "p1", "proposed_text": "x", "role": "affected"},
        {"paragraph_anchor": "p2", "proposed_text": "y", "role": "affected"},
    ])
    assert r.status_code == 422

    r = _create_proposal(client, anchors=[
        {"paragraph_anchor": "p1", "proposed_text": "x", "role": "primary"},
        {"paragraph_anchor": "p2", "proposed_text": "y", "role": "primary"},
    ])
    assert r.status_code == 422


def test_cross_cutting_proposal_lifecycle(client):
    # Create a proposal that touches THREE paragraphs
    r = _create_proposal(client, anchors=[
        {"paragraph_anchor": "p1", "proposed_text": "§ 1. Ny formulering.", "role": "primary"},
        {"paragraph_anchor": "p2", "proposed_text": "§ 2. Følge-ændring.", "role": "affected"},
        {"paragraph_anchor": "p3", "proposed_text": "§ 3. Konsekvens-ændring.", "role": "affected"},
    ])
    assert r.status_code == 200, r.text
    assert r.json()["anchor_count"] == 3
    pid = r.json()["id"]

    detail = client.get(f"/proposals/{pid}").json()
    assert detail["title"].startswith("Bedre fraværsregler")
    assert len(detail["anchors"]) == 3
    primary = [a for a in detail["anchors"] if a["role"] == "primary"]
    assert len(primary) == 1 and primary[0]["paragraph_anchor"] == "p1"
    assert {a["paragraph_anchor"] for a in detail["anchors"]} == {"p1", "p2", "p3"}

    # Each anchor has its own proposed_text
    p2_anchor = next(a for a in detail["anchors"] if a["paragraph_anchor"] == "p2")
    assert p2_anchor["proposed_text"] == "§ 2. Følge-ændring."


def test_listing_per_paragraph_finds_proposals_via_any_anchor(client):
    r = _create_proposal(client, anchors=[
        {"paragraph_anchor": "p1", "proposed_text": "primary", "role": "primary"},
        {"paragraph_anchor": "p3", "proposed_text": "affected", "role": "affected"},
    ])
    pid = r.json()["id"]

    # Listing for p3 should find this proposal even though it's not the primary
    p3_list = client.get("/proposals", params={"law_slug": "test-bek", "anchor": "p3"}).json()
    assert len(p3_list) == 1
    assert p3_list[0]["id"] == pid
    assert p3_list[0]["match_role"] == "affected"

    p1_list = client.get("/proposals", params={"law_slug": "test-bek", "anchor": "p1"}).json()
    assert p1_list[0]["match_role"] == "primary"

    # Listing for p2 (not in this proposal) returns nothing
    p2_list = client.get("/proposals", params={"law_slug": "test-bek", "anchor": "p2"}).json()
    assert p2_list == []


def test_comment_and_vote_on_cross_cutting_proposal(client):
    r = _create_proposal(client)
    pid = r.json()["id"]

    client.post(f"/proposals/{pid}/comments", json={
        "author_pseudonym": "elev_bo", "body": "Enig", "stance": "support"
    }).raise_for_status()
    v = client.post(f"/proposals/{pid}/vote", json={
        "voter_pseudonym": "elev_bo", "weight": 5
    }).json()
    assert v["credits_spent"] == 25
    assert v["tally"]["voters"] == 1


def test_unknown_anchor_rejected(client):
    r = _create_proposal(client, anchors=[
        {"paragraph_anchor": "p999", "proposed_text": "x", "role": "primary"},
    ])
    assert r.status_code == 404


def test_duplicate_anchor_in_same_proposal_rejected(client):
    r = _create_proposal(client, anchors=[
        {"paragraph_anchor": "p1", "proposed_text": "a", "role": "primary"},
        {"paragraph_anchor": "p1", "proposed_text": "b", "role": "affected"},
    ])
    assert r.status_code == 422


def test_qv_clamps_at_nine(client):
    pid = _create_proposal(client).json()["id"]
    bad = client.post(f"/proposals/{pid}/vote", json={"voter_pseudonym": "loud", "weight": 99})
    assert bad.status_code == 422


def test_copilot_turn_via_api(client):
    r = client.post("/copilot/turn", json={
        "law_slug": "test-bek",
        "paragraph_anchor": "p1",
        "history": [],
        "user_pseudonym": "elev_anna",
    })
    assert r.status_code == 200
    assert r.json()["state"] == "asking"


def test_navigator_search_returns_relevant_paragraphs(client):
    r = client.post("/navigator/search", json={
        "law_slug": "test-bek",
        "intent": "Jeg vil ændre reglerne om fravær",
    })
    assert r.status_code == 200
    results = r.json()["results"]
    # All test paragraphs contain the word "fravær" so all should match
    assert len(results) > 0
    assert all("anchor" in r and "score" in r and "reasoning" in r for r in results)
