from typing import Literal

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.db import get_db
from app.models import Comment, Law, Paragraph, Proposal, ProposalAnchor, Vote
from app.services.voting import quadratic_cost, tally

router = APIRouter(prefix="/proposals", tags=["proposals"])


class AnchorIn(BaseModel):
    paragraph_anchor: str
    proposed_text: str = Field(min_length=1)
    role: Literal["primary", "affected"] = "affected"


class ProposalIn(BaseModel):
    law_slug: str
    title: str = Field(min_length=5, max_length=200)
    # Substantive guard-rail: rationale must be >=30 chars (anti-spam).
    intent: str = Field(min_length=10)
    rationale: str = Field(min_length=30)
    author_pseudonym: str = Field(min_length=1, max_length=64)
    anchors: list[AnchorIn] = Field(min_length=1)
    affected_groups: list[str] = Field(default_factory=list)


class CommentIn(BaseModel):
    author_pseudonym: str = Field(min_length=1, max_length=64)
    body: str = Field(min_length=3)
    stance: Literal["support", "object", "modify"]


class VoteIn(BaseModel):
    voter_pseudonym: str = Field(min_length=1, max_length=64)
    # QV clamp: ±9 -> 81 credits. Pluralism guard against domination.
    weight: int = Field(ge=-9, le=9)


def _resolve_paragraph(db: Session, law_slug: str, anchor: str) -> Paragraph:
    para = db.scalar(
        select(Paragraph).join(Law).where(Law.slug == law_slug, Paragraph.anchor == anchor)
    )
    if not para:
        raise HTTPException(404, f"paragraph {anchor!r} not found in law {law_slug!r}")
    return para


def _serialize_anchor(a: ProposalAnchor) -> dict:
    return {
        "paragraph_anchor": a.paragraph.anchor,
        "paragraph_chapter": a.paragraph.chapter,
        "paragraph_heading": a.paragraph.heading,
        "paragraph_text": a.paragraph.text,
        "proposed_text": a.proposed_text,
        "role": a.role,
    }


def _serialize_proposal(p: Proposal) -> dict:
    return {
        "id": p.id,
        "title": p.title,
        "intent": p.intent,
        "rationale": p.rationale,
        "author": p.author_pseudonym,
        "affected_groups": p.affected_groups.split("\n") if p.affected_groups else [],
        "status": p.status,
        "created_at": p.created_at.isoformat(),
        "anchors": [_serialize_anchor(a) for a in p.anchors],
        "tally": tally([(v.weight, v.credits_spent) for v in p.votes]),
        "comments": [
            {
                "id": c.id,
                "author": c.author_pseudonym,
                "body": c.body,
                "stance": c.stance,
                "created_at": c.created_at.isoformat(),
            }
            for c in sorted(p.comments, key=lambda c: c.id)
        ],
    }


def _list_summary(p: Proposal, anchor_filter: str | None = None) -> dict:
    anchors = [
        {"paragraph_anchor": a.paragraph.anchor, "role": a.role}
        for a in p.anchors
    ]
    return {
        "id": p.id,
        "title": p.title,
        "intent": p.intent[:200],
        "author": p.author_pseudonym,
        "status": p.status,
        "created_at": p.created_at.isoformat(),
        "anchors": anchors,
        "anchor_count": len(anchors),
        "comments_count": len(p.comments),
        "tally": tally([(v.weight, v.credits_spent) for v in p.votes]),
        # When listing per-paragraph, surface that paragraph's role in this proposal
        "match_role": next(
            (a.role for a in p.anchors if a.paragraph.anchor == anchor_filter),
            None,
        ) if anchor_filter else None,
    }


@router.get("")
def list_proposals(law_slug: str, anchor: str | None = None, db: Session = Depends(get_db)):
    stmt = (
        select(Proposal)
        .join(ProposalAnchor)
        .join(Paragraph, Paragraph.id == ProposalAnchor.paragraph_id)
        .join(Law, Law.id == Paragraph.law_id)
        .where(Law.slug == law_slug)
    )
    if anchor:
        stmt = stmt.where(Paragraph.anchor == anchor)
    proposals = db.scalars(stmt.order_by(Proposal.id.desc()).distinct()).unique().all()
    return [_list_summary(p, anchor_filter=anchor) for p in proposals]


@router.post("")
def create_proposal(body: ProposalIn, db: Session = Depends(get_db)):
    # Resolve and validate all anchors before any insert
    seen: set[str] = set()
    primary_count = sum(1 for a in body.anchors if a.role == "primary")
    if primary_count != 1:
        raise HTTPException(422, "exactly one anchor must have role='primary'")

    resolved: list[tuple[Paragraph, AnchorIn]] = []
    for a in body.anchors:
        if a.paragraph_anchor in seen:
            raise HTTPException(422, f"anchor {a.paragraph_anchor!r} listed twice")
        seen.add(a.paragraph_anchor)
        resolved.append((_resolve_paragraph(db, body.law_slug, a.paragraph_anchor), a))

    proposal = Proposal(
        title=body.title,
        intent=body.intent,
        rationale=body.rationale,
        affected_groups="\n".join(body.affected_groups) if body.affected_groups else None,
        author_pseudonym=body.author_pseudonym,
        status="open",
    )
    db.add(proposal)
    db.flush()
    for paragraph, a in resolved:
        db.add(
            ProposalAnchor(
                proposal_id=proposal.id,
                paragraph_id=paragraph.id,
                role=a.role,
                proposed_text=a.proposed_text,
            )
        )
    db.commit()
    db.refresh(proposal)
    return {"id": proposal.id, "status": proposal.status, "anchor_count": len(resolved)}


@router.get("/{proposal_id}")
def get_proposal(proposal_id: int, db: Session = Depends(get_db)):
    p = db.get(Proposal, proposal_id)
    if not p:
        raise HTTPException(404, "proposal not found")
    return _serialize_proposal(p)


@router.post("/{proposal_id}/comments")
def add_comment(proposal_id: int, body: CommentIn, db: Session = Depends(get_db)):
    if not db.get(Proposal, proposal_id):
        raise HTTPException(404, "proposal not found")
    comment = Comment(
        proposal_id=proposal_id,
        author_pseudonym=body.author_pseudonym,
        body=body.body,
        stance=body.stance,
    )
    db.add(comment)
    db.commit()
    db.refresh(comment)
    return {
        "id": comment.id,
        "author": comment.author_pseudonym,
        "body": comment.body,
        "stance": comment.stance,
        "created_at": comment.created_at.isoformat(),
    }


@router.post("/{proposal_id}/vote")
def cast_vote(proposal_id: int, body: VoteIn, db: Session = Depends(get_db)):
    if not db.get(Proposal, proposal_id):
        raise HTTPException(404, "proposal not found")
    cost = quadratic_cost(body.weight)
    db.add(
        Vote(
            proposal_id=proposal_id,
            voter_pseudonym=body.voter_pseudonym,
            weight=body.weight,
            credits_spent=cost,
        )
    )
    db.commit()
    p = db.get(Proposal, proposal_id)
    return {
        "weight": body.weight,
        "credits_spent": cost,
        "tally": tally([(v.weight, v.credits_spent) for v in p.votes]),
    }
