# Prompt Changelog

Versionerede ændringer til alle system-prompts i `backend/app/ai/prompts/`. Dette er en del af **Gennemsigtigheds**-princippet (se [principper.md](principper.md)).

## copilot_v1 — 2026-05-06

Første version. Multi-turn dialog (max 5 turns) der hjælper bruger med at formulere et ændringsforslag. Returnerer JSON med `state` ∈ {asking, drafting, blocked} og evt. `draft` (rationale, proposed_text, affected_groups, minority_warnings).

Honorerer:
- **Agentivitet**: Co-pilot dikterer aldrig — stiller spørgsmål, samler brugerens egne ord. Forbyder at modsige brugerens intention.
- **Gennemsigtighed**: Hver tur audit-logges med fuld history + output.
- **Pluralisme**: Eksplicit guard-rail om at returnere `state=blocked` hvis forslag svækker mindretals rettigheder.
- **Broderskab**: Opfordrer til samtale med berørte parter.

Kendte begrænsninger:
- Stub-mode kan ikke ægte vurdere mindretalspåvirkning (markeres med `[STUB]`-prefiks).
- Ingen mekanisme endnu til at opdage subtile udelukkelser (kræver Mægler-rolle senere).
- 5-turn cap kan være for lavt for komplekse forslag.

## translator_v1 — 2026-05-06

Første version. Returnerer JSON med tre niveauer: `raw`, `everyday`, `for_me`.

Honorerer:
- **Agentivitet**: forbyder normativt sprog i `for_me`
- **Gennemsigtighed**: instruktion om at flagge flertydighed
- **Pluralisme**: kræver eksplicit nævnelse af minoritetspåvirkning

Kendte begrænsninger:
- Ingen mekanisme til at returnere "jeg ved det ikke" på paragraf-niveau (kun stk-niveau via `null`)
- Ikke testet mod paragraffer der refererer ud af sig selv (krydshenvisninger)
