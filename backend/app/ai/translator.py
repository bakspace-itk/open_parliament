"""Translator role: produces a 3-level explanation of a law paragraph.

Honors the *Gennemsigtighed* principle: every invocation is logged with
prompt version, model, references, and output.

Two backends:
  - "stub":  deterministic placeholder output. No external calls. Lets dev
             demo the 3-level UI without Azure creds. Marked clearly as a stub.
  - "azure": Azure OpenAI in EU region. Used in pilot/prod.
"""

import json
from datetime import datetime
from pathlib import Path

from sqlalchemy.orm import Session

from app.config import settings
from app.models import AuditEntry, Paragraph

PROMPT_PATH = Path(__file__).parent / "prompts" / "translator_v1.md"
PROMPT_VERSION = "translator_v1"
STUB_MODEL = "stub-translator-v1"


def _load_prompt() -> str:
    return PROMPT_PATH.read_text(encoding="utf-8")


def _stub_translate(paragraph: Paragraph) -> tuple[str, str]:
    """Deterministic placeholder output. Marked clearly as a stub so users never
    mistake it for a real legal explanation."""
    payload = {
        "raw": paragraph.text,
        "everyday": (
            f"[STUB · ingen LLM kaldt] Hverdagssprogs-version af {paragraph.anchor} "
            "vil være tilgængelig når Azure OpenAI er konfigureret. Indtil da viser "
            "stub-tilstand kun den rå paragraf."
        ),
        "for_me": (
            "[STUB · ingen LLM kaldt] Konkrete eksempler på hvordan paragraffen "
            "påvirker en gymnasieelevs hverdag genereres af AI-Oversætteren når "
            "OP_LLM_MODE=azure."
        ),
    }
    return STUB_MODEL, json.dumps(payload, ensure_ascii=False)


def _llm_translate(user_input: str) -> tuple[str, str]:
    from app.ai.client import resolve_client_and_model

    client, model = resolve_client_and_model()
    response = client.chat.completions.create(
        model=model,
        messages=[
            {"role": "system", "content": _load_prompt()},
            {"role": "user", "content": user_input},
        ],
        response_format={"type": "json_object"},
        temperature=0.2,
    )
    return model, response.choices[0].message.content or "{}"


def translate_paragraph(paragraph: Paragraph, db: Session, user_pseudonym: str | None = None) -> dict:
    user_input = f"Anchor: {paragraph.anchor}\nHeading: {paragraph.heading or ''}\n\n{paragraph.text}"

    if settings.llm_mode == "stub":
        model, output_text = _stub_translate(paragraph)
    else:
        model, output_text = _llm_translate(user_input)

    db.add(
        AuditEntry(
            role="translator",
            prompt_version=PROMPT_VERSION,
            principles_version=settings.principles_version,
            model=model,
            user_pseudonym=user_pseudonym,
            references=json.dumps([paragraph.anchor]),
            input_text=user_input,
            output_text=output_text,
            created_at=datetime.utcnow(),
        )
    )
    db.commit()

    try:
        return json.loads(output_text)
    except json.JSONDecodeError:
        return {"raw": paragraph.text, "everyday": None, "for_me": None, "error": "parse_failed"}
