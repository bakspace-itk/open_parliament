"""Navigator role: ranks paragraphs in a law by relevance to a user's intent.

Two backends:
  - "stub": Jaccard token-overlap between intent and paragraph text. Plenty
            for demo; deterministic so frontend dev is predictable.
  - LLM:    Pass the law as a structured list to the model and parse JSON
            results. Works the same for azure or openai_compat.
"""

from __future__ import annotations

import json
import re
from datetime import datetime
from pathlib import Path

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.config import settings
from app.models import AuditEntry, Law, Paragraph

PROMPT_PATH = Path(__file__).parent / "prompts" / "navigator_v1.md"
PROMPT_VERSION = "navigator_v1"
STUB_MODEL = "stub-navigator-v1"
TOP_K = 6
MIN_SCORE = 0.05

_STOPWORDS = {
    "og", "at", "som", "der", "det", "den", "de", "en", "et", "i", "for", "til",
    "er", "om", "på", "med", "af", "kan", "skal", "har", "ikke", "men", "eller",
    "fra", "nu", "så", "vi", "jeg", "du", "han", "hun", "min", "mit", "din",
    "dit", "vores", "deres", "dette", "disse", "stk", "§", "lov", "lovens",
}


_STEM_LEN = 5


def _tokenize(text: str) -> set[str]:
    """Return stemmed token set. Stem = first 5 chars — a crude approximation
    that handles Danish suffix variation (fravær / fraværet / fraværsregler)."""
    tokens = re.findall(r"[a-zæøå]{3,}", (text or "").lower())
    return {t[:_STEM_LEN] for t in tokens if t not in _STOPWORDS}


def _jaccard(a: set[str], b: set[str]) -> float:
    if not a or not b:
        return 0.0
    return len(a & b) / len(a | b)


# ---------- stub backend ----------


def _stub_navigate(intent: str, paragraphs: list[Paragraph]) -> list[dict]:
    intent_tokens = _tokenize(intent)
    if not intent_tokens:
        return []

    scored = []
    for para in paragraphs:
        para_text = " ".join(filter(None, [para.heading, para.chapter, para.text]))
        para_tokens = _tokenize(para_text)
        score = _jaccard(intent_tokens, para_tokens)
        if score < MIN_SCORE:
            continue
        overlap = sorted(intent_tokens & para_tokens)
        reasoning = (
            f"[STUB · keyword-match] Paragraffen indeholder ord du nævnte: "
            f"{', '.join(overlap[:5])}."
        )
        scored.append({"anchor": para.anchor, "score": round(score, 3), "reasoning": reasoning})

    scored.sort(key=lambda r: r["score"], reverse=True)
    return scored[:TOP_K]


# ---------- LLM backend ----------


def _summarize_for_prompt(paragraphs: list[Paragraph], max_chars: int = 240) -> str:
    lines = []
    for p in paragraphs:
        snippet = (p.text or "").replace("\n", " ")
        if len(snippet) > max_chars:
            snippet = snippet[:max_chars] + "…"
        meta = " · ".join(filter(None, [p.chapter, p.heading]))
        lines.append(f"{p.anchor} | {meta}\n  {snippet}")
    return "\n".join(lines)


def _llm_navigate(intent: str, paragraphs: list[Paragraph]) -> tuple[str, list[dict]]:
    from app.ai.client import resolve_client_and_model

    client, model = resolve_client_and_model()
    user_payload = (
        f"Bruger-intention:\n{intent}\n\n"
        f"Paragraffer i loven (vælg de mest relevante):\n"
        f"{_summarize_for_prompt(paragraphs)}"
    )
    response = client.chat.completions.create(
        model=model,
        messages=[
            {"role": "system", "content": PROMPT_PATH.read_text(encoding="utf-8")},
            {"role": "user", "content": user_payload},
        ],
        response_format={"type": "json_object"},
        temperature=0.2,
    )
    raw = response.choices[0].message.content or "{}"
    try:
        parsed = json.loads(raw)
        results = parsed.get("results", [])
    except json.JSONDecodeError:
        results = []
    return model, results


# ---------- public entrypoint ----------


def navigate(intent: str, law_slug: str, db: Session, user_pseudonym: str | None = None) -> list[dict]:
    paragraphs = db.scalars(
        select(Paragraph).join(Law).where(Law.slug == law_slug).order_by(Paragraph.order)
    ).all()
    if not paragraphs:
        return []

    if settings.llm_mode == "stub":
        results = _stub_navigate(intent, paragraphs)
        model = STUB_MODEL
    else:
        model, results = _llm_navigate(intent, paragraphs)

    db.add(
        AuditEntry(
            role="navigator",
            prompt_version=PROMPT_VERSION,
            principles_version=settings.principles_version,
            model=model,
            user_pseudonym=user_pseudonym,
            references=json.dumps([r["anchor"] for r in results]),
            input_text=intent,
            output_text=json.dumps(results, ensure_ascii=False),
            created_at=datetime.utcnow(),
        )
    )
    db.commit()
    return results
