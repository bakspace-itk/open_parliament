from datetime import datetime

from sqlalchemy import Integer, String, Text, DateTime
from sqlalchemy.orm import Mapped, mapped_column

from app.db import Base


class AuditEntry(Base):
    """Append-only log of every AI invocation. Required for transparency principle."""

    __tablename__ = "audit_entries"

    id: Mapped[int] = mapped_column(primary_key=True)
    role: Mapped[str] = mapped_column(String(32), index=True)  # translator|copilot|mediator|amplifier
    prompt_version: Mapped[str] = mapped_column(String(64))
    principles_version: Mapped[str] = mapped_column(String(32))
    model: Mapped[str] = mapped_column(String(128))
    user_pseudonym: Mapped[str | None] = mapped_column(String(64))
    references: Mapped[str | None] = mapped_column(Text)  # JSON: list of paragraph anchors
    input_text: Mapped[str] = mapped_column(Text)
    output_text: Mapped[str] = mapped_column(Text)
    principle_check: Mapped[str | None] = mapped_column(Text)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow, index=True)
