"""Ingest a Danish law document from Retsinformation into the database.

Retsinformation serves a JS SPA at the canonical ELI URL, but exposes a
LexDania XML representation at <eli>/xml. We parse that — it's a clean
structured document with stable anchors at Paragraf/Stk granularity.

Anchor format:
    p<N>           for § N (the body of the first Stk if there's only one)
    p<N>-stk<M>    for § N, Stk. M

Default target: BEK nr 497 af 18/05/2017 — Bekendtgørelse om de gymnasiale
uddannelser. Note: ELI metadata may show an EndDate while Status remains
"Valid" (this happens when amendments are folded in); we record the
SourceVersion verbatim so users can see exactly which snapshot we ingested.

Usage:
    python scripts/ingest_retsinformation.py
    python scripts/ingest_retsinformation.py --eli https://www.retsinformation.dk/eli/lta/2019/1338 --slug studie-og-ordensregler
    python scripts/ingest_retsinformation.py --dry-run     # parse + write markdown only
"""

from __future__ import annotations

import argparse
import sys
from dataclasses import dataclass
from pathlib import Path

import httpx
from lxml import etree
from sqlalchemy import select

PROJECT_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(PROJECT_ROOT / "backend"))

from app.db import Base, SessionLocal, engine  # noqa: E402
from app.models import Law, Paragraph  # noqa: E402

DEFAULT_ELI = "https://www.retsinformation.dk/eli/lta/2017/497"
DATA_DIR = PROJECT_ROOT / "data"
CACHE_DIR = DATA_DIR / "cache"
DATA_DIR.mkdir(exist_ok=True)
CACHE_DIR.mkdir(exist_ok=True)


@dataclass
class ParsedParagraph:
    anchor: str
    chapter: str | None
    heading: str | None  # group-level Rubrica (e.g. "Grundforløb")
    text: str
    order: int


def _text(elem) -> str:
    """Concatenate Char text inside an element, stripping LexDania noise."""
    if elem is None:
        return ""
    chars = elem.findall(".//Char")
    return " ".join((c.text or "").strip() for c in chars if (c.text or "").strip())


def _stk_text(stk) -> str:
    """Render a single Stk including any numbered list items inside it."""
    parts: list[str] = []
    # The Stk's own Explicatus (e.g. "Stk. 2.") is metadata; skip it from body.
    # Walk Exitus children in document order.
    for exitus in stk.findall("Exitus"):
        # Direct Linea children
        direct = " ".join(
            (c.text or "").strip()
            for linea in exitus.findall("Linea")
            for c in linea.findall("Char")
            if (c.text or "").strip()
        )
        if direct:
            parts.append(direct)
        # Numbered/lettered list items
        for indent in exitus.findall(".//Indentatio"):
            label_el = indent.find("Explicatus")
            label = (label_el.text or "").strip() if label_el is not None else ""
            body = _text(indent.find("Exitus"))
            if label or body:
                parts.append(f"  {label} {body}".rstrip())
    return "\n".join(p for p in parts if p)


def parse_xml(xml_bytes: bytes) -> tuple[str, str, list[ParsedParagraph]]:
    """Parse a LexDania XML document.

    Returns (title, source_version, paragraphs).
    """
    root = etree.fromstring(xml_bytes)
    title = (root.findtext(".//Meta/DocumentTitle") or "Untitled").strip()
    bek_no = (root.findtext(".//Meta/Number") or "").strip()
    year = (root.findtext(".//Meta/Year") or "").strip()
    dies_signi = (root.findtext(".//Meta/DiesSigni") or "").strip()
    source_version = f"BEK {bek_no} af {dies_signi}" if bek_no else year

    paragraphs: list[ParsedParagraph] = []
    order = 0
    for kapitel in root.findall(".//Kapitel"):
        kap_label = (kapitel.findtext("Explicatus") or "").strip()
        kap_title = _text(kapitel.find("Rubrica"))
        chapter = f"{kap_label} — {kap_title}" if kap_title else kap_label or None

        for gruppe in kapitel.findall("ParagrafGruppe"):
            heading = _text(gruppe.find("Rubrica")) or None
            for paragraf in gruppe.findall("Paragraf"):
                p_local = paragraf.get("localId") or ""
                p_explic = (paragraf.findtext("Explicatus") or "").strip()
                stks = paragraf.findall("Stk")
                if len(stks) == 1:
                    body = _stk_text(stks[0])
                    if body:
                        order += 1
                        paragraphs.append(
                            ParsedParagraph(
                                anchor=f"p{p_local}",
                                chapter=chapter,
                                heading=heading,
                                text=f"{p_explic} {body}".strip(),
                                order=order,
                            )
                        )
                else:
                    for i, stk in enumerate(stks, start=1):
                        body = _stk_text(stk)
                        if not body:
                            continue
                        order += 1
                        if i == 1:
                            anchor = f"p{p_local}-stk1"
                            text = f"{p_explic} {body}".strip()
                        else:
                            anchor = f"p{p_local}-stk{i}"
                            text = f"Stk. {i}. {body}"
                        paragraphs.append(
                            ParsedParagraph(
                                anchor=anchor,
                                chapter=chapter,
                                heading=heading if i == 1 else None,
                                text=text,
                                order=order,
                            )
                        )
    return title, source_version, paragraphs


def write_markdown(slug: str, title: str, source_url: str, source_version: str, paragraphs: list[ParsedParagraph]) -> Path:
    path = DATA_DIR / f"{slug}.md"
    lines = [f"# {title}", "", f"Kilde: {source_url}  ", f"Version: {source_version}", ""]
    last_chapter = None
    last_heading = None
    for p in paragraphs:
        if p.chapter != last_chapter:
            lines.extend(["", f"## {p.chapter}", ""])
            last_chapter = p.chapter
            last_heading = None
        if p.heading and p.heading != last_heading:
            lines.extend(["", f"### {p.heading}", ""])
            last_heading = p.heading
        lines.append(f'<a id="{p.anchor}"></a>')
        lines.append(f"**{p.anchor}** {p.text}")
        lines.append("")
    path.write_text("\n".join(lines), encoding="utf-8")
    return path


def upsert_db(slug: str, title: str, source_url: str, source_version: str, paragraphs: list[ParsedParagraph]) -> None:
    Base.metadata.create_all(engine)
    with SessionLocal() as db:
        law = db.scalar(select(Law).where(Law.slug == slug))
        if law is None:
            law = Law(slug=slug, title=title, source_url=source_url, source_version=source_version)
            db.add(law)
            db.flush()
        else:
            law.title = title
            law.source_url = source_url
            law.source_version = source_version
            law.paragraphs.clear()
            db.flush()
        for p in paragraphs:
            db.add(
                Paragraph(
                    law_id=law.id,
                    anchor=p.anchor,
                    chapter=p.chapter,
                    heading=p.heading,
                    text=p.text,
                    order=p.order,
                )
            )
        db.commit()


def fetch_xml(eli_url: str, cache_key: str | None = None) -> bytes:
    xml_url = eli_url.rstrip("/") + "/xml"
    cache_path = CACHE_DIR / f"{cache_key or 'fetch'}.xml" if cache_key else None
    if cache_path and cache_path.exists():
        print(f"Using cached {cache_path}")
        return cache_path.read_bytes()
    print(f"Fetching {xml_url} ...")
    resp = httpx.get(
        xml_url,
        headers={"User-Agent": "OpenParliament/0.1 (research; kriba@aarhus.dk)"},
        follow_redirects=True,
        timeout=30,
    )
    resp.raise_for_status()
    if cache_path:
        cache_path.write_bytes(resp.content)
    return resp.content


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--eli", default=DEFAULT_ELI, help="Retsinformation ELI URL (without /xml suffix)")
    ap.add_argument("--slug", default="gymnasiebekendtgoerelsen")
    ap.add_argument("--dry-run", action="store_true", help="parse + write markdown only, skip DB")
    ap.add_argument("--xml-file", help="parse a local XML file instead of fetching")
    args = ap.parse_args()

    xml_bytes = Path(args.xml_file).read_bytes() if args.xml_file else fetch_xml(args.eli, cache_key=args.slug)

    title, source_version, paragraphs = parse_xml(xml_bytes)
    print(f"Parsed {len(paragraphs)} paragraphs from '{title}' ({source_version})")
    if not paragraphs:
        print("WARNING: no paragraphs parsed — XML schema may have changed.")
        return 1

    md_path = write_markdown(args.slug, title, args.eli, source_version, paragraphs)
    print(f"Wrote markdown: {md_path}")

    if args.dry_run:
        return 0

    upsert_db(args.slug, title, args.eli, source_version, paragraphs)
    print(f"DB upsert complete: law slug='{args.slug}', {len(paragraphs)} paragraphs.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
