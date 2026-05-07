"""Co-pilot role: helps a user formulate a constructive amendment proposal.

Multi-turn, stateless on the backend — the frontend holds the message history
and sends the full thread on each call. Each turn is audit-logged.

Mirrors the structure of `translator.py`:
  - stub backend for local dev / demo without LLM credentials
  - LLM backend (azure or openai_compat) for pilot/prod
  - every invocation writes an AuditEntry row
"""

from __future__ import annotations

import json
from datetime import datetime
from pathlib import Path
from typing import Literal, TypedDict

from sqlalchemy.orm import Session

from app.config import settings
from app.models import AuditEntry

PROMPT_PATH = Path(__file__).parent / "prompts" / "copilot_v1.md"
PROMPT_VERSION = "copilot_v1"
STUB_MODEL = "stub-copilot-v1"
MAX_TURNS = 5
DRAFT_AT_TURN = 4  # stub: ask 3 questions, draft on the 4th turn


class Message(TypedDict):
    role: Literal["user", "assistant"]
    content: str


def _load_prompt() -> str:
    return PROMPT_PATH.read_text(encoding="utf-8")


# ---------- stub backend ----------

_STUB_QUESTIONS = [
    "Tak for at engagere dig i lovgivningen. Lad os starte med behovet: "
    "hvad er det grundlæggende problem bag dit ønske om at ændre denne paragraf? "
    "Beskriv situationen i dine egne ord.",
    "Tak. Hvilke andre grupper end dig selv kunne blive påvirket af din ændring? "
    "Tænk både på dem der vinder noget — og dem der måske taber noget.",
    "Sidste spørgsmål: hvad er den mindst-indgribende formulering der løser dit "
    "behov? Vi vil gerne undgå at ændre mere end nødvendigt.",
]


def _user_messages(history: list[Message]) -> list[str]:
    return [m["content"] for m in history if m["role"] == "user"]


def _stub_turn(history: list[Message], paragraph_anchor: str) -> dict:
    user_count = len(_user_messages(history))
    if user_count == 0:
        return {
            "state": "asking",
            "message": _STUB_QUESTIONS[0].replace("denne paragraf", paragraph_anchor),
        }
    if user_count < DRAFT_AT_TURN - 1:
        return {"state": "asking", "message": _STUB_QUESTIONS[user_count]}

    # Drafting — concatenate the user's own words into a faithful summary.
    answers = _user_messages(history)
    rationale = answers[0] if answers else ""
    affected = answers[1] if len(answers) > 1 else ""
    proposed = answers[2] if len(answers) > 2 else ""
    return {
        "state": "drafting",
        "message": (
            "[STUB · ingen LLM kaldt] Her er et udkast bygget af dine egne svar. "
            "Du kan redigere det før du indsender, eller forkaste det helt."
        ),
        "draft": {
            "rationale": f"[STUB] {rationale}",
            "proposed_text": f"[STUB-udkast af {paragraph_anchor}] {proposed or rationale}",
            "affected_groups": [g.strip() for g in affected.split(",") if g.strip()] or ["uspecificeret"],
            "minority_warnings": (
                "Stub-tilstand kan ikke vurdere mindretalspåvirkning. "
                "Aktivér Azure OpenAI eller selv-hostet LLM for ægte vurdering."
            ),
        },
    }


# ---------- LLM backend (azure / openai_compat) ----------


def _llm_turn(history: list[Message], paragraph_text: str, paragraph_anchor: str) -> tuple[str, dict]:
    from app.ai.client import resolve_client_and_model

    client, model = resolve_client_and_model()
    messages = [
        {"role": "system", "content": _load_prompt()},
        {
            "role": "system",
            "content": (
                f"Den paragraf brugeren foreslår at ændre er {paragraph_anchor}:\n\n"
                f"{paragraph_text}"
            ),
        },
        *history,
    ]
    response = client.chat.completions.create(
        model=model,
        messages=messages,
        response_format={"type": "json_object"},
        temperature=0.3,
    )
    raw = response.choices[0].message.content or "{}"
    try:
        parsed = json.loads(raw)
    except json.JSONDecodeError:
        parsed = {
            "state": "asking",
            "message": "Jeg er ikke sikker på jeg forstod. Kan du formulere dit svar igen?",
        }
    return model, parsed


# ---------- public entrypoint ----------


def copilot_turn(
    *,
    history: list[Message],
    paragraph_anchor: str,
    paragraph_text: str,
    db: Session,
    user_pseudonym: str | None = None,
) -> dict:
    """Run one Co-pilot turn and persist an audit entry."""
    if len(_user_messages(history)) >= MAX_TURNS:
        result = {
            "state": "drafting",
            "message": "Vi har talt nok. Her er et udkast — du beslutter selv om du vil indsende det.",
            "draft": {
                "rationale": "Brugerens svar har overskredet 5 turns; udkast er baseret på det indsamlede.",
                "proposed_text": f"[Udkast af {paragraph_anchor} — kræver redigering]",
                "affected_groups": ["uspecificeret"],
                "minority_warnings": "Co-pilot havde ikke nok info til en grundig vurdering.",
            },
        }
        model = "guard-max-turns"
    elif settings.llm_mode == "stub":
        result = _stub_turn(history, paragraph_anchor)
        model = STUB_MODEL
    else:
        model, result = _llm_turn(history, paragraph_text, paragraph_anchor)

    principle_check = "blocked" if result.get("state") == "blocked" else None
    db.add(
        AuditEntry(
            role="copilot",
            prompt_version=PROMPT_VERSION,
            principles_version=settings.principles_version,
            model=model,
            user_pseudonym=user_pseudonym,
            references=json.dumps([paragraph_anchor]),
            input_text=json.dumps(history, ensure_ascii=False),
            output_text=json.dumps(result, ensure_ascii=False),
            principle_check=principle_check,
            created_at=datetime.utcnow(),
        )
    )
    db.commit()
    return result
