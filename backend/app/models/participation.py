from datetime import datetime

from sqlalchemy import ForeignKey, Integer, String, Text, DateTime, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db import Base


class Proposal(Base):
    """A user-authored amendment proposal anchored to one or more paragraphs.

    A single proposal may touch multiple paragraphs (cross-cutting change).
    The user's overarching intent lives on the proposal itself; the concrete
    text replacement lives on each ProposalAnchor row.
    """

    __tablename__ = "proposals"

    id: Mapped[int] = mapped_column(primary_key=True)
    title: Mapped[str] = mapped_column(String(200))
    intent: Mapped[str] = mapped_column(Text)  # cross-cutting concern in plain language
    rationale: Mapped[str] = mapped_column(Text)
    affected_groups: Mapped[str | None] = mapped_column(Text)  # newline-joined list
    author_pseudonym: Mapped[str] = mapped_column(String(64), index=True)
    status: Mapped[str] = mapped_column(String(32), default="open")  # draft|open|synthesized|closed
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)

    anchors: Mapped[list["ProposalAnchor"]] = relationship(
        back_populates="proposal", cascade="all, delete-orphan", order_by="ProposalAnchor.id"
    )
    comments: Mapped[list["Comment"]] = relationship(back_populates="proposal", cascade="all, delete-orphan")
    votes: Mapped[list["Vote"]] = relationship(back_populates="proposal", cascade="all, delete-orphan")


class ProposalAnchor(Base):
    """Links a Proposal to a Paragraph with the proposed replacement text.

    role="primary" is where the proposal was authored from; role="affected" is
    additional paragraphs the proposer flagged as touched by the same change.
    """

    __tablename__ = "proposal_anchors"
    __table_args__ = (UniqueConstraint("proposal_id", "paragraph_id"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    proposal_id: Mapped[int] = mapped_column(ForeignKey("proposals.id", ondelete="CASCADE"), index=True)
    paragraph_id: Mapped[int] = mapped_column(ForeignKey("paragraphs.id"), index=True)
    role: Mapped[str] = mapped_column(String(16), default="primary")  # primary|affected
    proposed_text: Mapped[str] = mapped_column(Text)

    proposal: Mapped[Proposal] = relationship(back_populates="anchors")
    paragraph: Mapped["Paragraph"] = relationship()  # type: ignore[name-defined]  # noqa: F821


class Comment(Base):
    __tablename__ = "comments"

    id: Mapped[int] = mapped_column(primary_key=True)
    proposal_id: Mapped[int] = mapped_column(ForeignKey("proposals.id", ondelete="CASCADE"), index=True)
    author_pseudonym: Mapped[str] = mapped_column(String(64))
    body: Mapped[str] = mapped_column(Text)
    stance: Mapped[str] = mapped_column(String(16))  # support|object|modify
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)

    proposal: Mapped[Proposal] = relationship(back_populates="comments")


class Vote(Base):
    """Quadratic-voting record. credits_spent = abs(weight)**2."""

    __tablename__ = "votes"

    id: Mapped[int] = mapped_column(primary_key=True)
    proposal_id: Mapped[int] = mapped_column(ForeignKey("proposals.id", ondelete="CASCADE"), index=True)
    voter_pseudonym: Mapped[str] = mapped_column(String(64), index=True)
    weight: Mapped[int] = mapped_column(Integer)
    credits_spent: Mapped[int] = mapped_column(Integer)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)

    proposal: Mapped[Proposal] = relationship(back_populates="votes")
