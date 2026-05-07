from datetime import datetime

from sqlalchemy import ForeignKey, Integer, String, Text, DateTime
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db import Base


class Law(Base):
    """A versioned legal document (e.g. Gymnasiebekendtgørelsen)."""

    __tablename__ = "laws"

    id: Mapped[int] = mapped_column(primary_key=True)
    slug: Mapped[str] = mapped_column(String(128), unique=True, index=True)
    title: Mapped[str] = mapped_column(String(512))
    source_url: Mapped[str] = mapped_column(String(1024))
    source_version: Mapped[str] = mapped_column(String(64))
    ingested_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)

    paragraphs: Mapped[list["Paragraph"]] = relationship(
        back_populates="law", cascade="all, delete-orphan", order_by="Paragraph.order"
    )


class Paragraph(Base):
    """A stable-anchored unit of law text (paragraf or stk.)."""

    __tablename__ = "paragraphs"

    id: Mapped[int] = mapped_column(primary_key=True)
    law_id: Mapped[int] = mapped_column(ForeignKey("laws.id", ondelete="CASCADE"), index=True)
    anchor: Mapped[str] = mapped_column(String(64), index=True)  # e.g. "p12-stk2"
    chapter: Mapped[str | None] = mapped_column(String(256))
    heading: Mapped[str | None] = mapped_column(String(512))
    text: Mapped[str] = mapped_column(Text)
    order: Mapped[int] = mapped_column(Integer)

    law: Mapped[Law] = relationship(back_populates="paragraphs")
