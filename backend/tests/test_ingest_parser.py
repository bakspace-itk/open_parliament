"""Regression tests for the LexDania XML parser used by the ingest script."""

import importlib.util
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent.parent
FIXTURE = Path(__file__).parent / "fixtures" / "mini_lex.xml"


def _load_ingest():
    sys.modules.setdefault("app", type(sys)("app"))
    db_stub = type(sys)("app.db")
    db_stub.Base = db_stub.SessionLocal = db_stub.engine = None
    sys.modules["app.db"] = db_stub
    models_stub = type(sys)("app.models")
    models_stub.Law = models_stub.Paragraph = None
    sys.modules["app.models"] = models_stub
    spec = importlib.util.spec_from_file_location(
        "ingest", ROOT / "scripts" / "ingest_retsinformation.py"
    )
    module = importlib.util.module_from_spec(spec)
    sys.modules["ingest"] = module
    spec.loader.exec_module(module)
    return module


def test_parser_extracts_anchors_and_text():
    ingest = _load_ingest()
    title, version, paras = ingest.parse_xml(FIXTURE.read_bytes())

    assert title == "Testbekendtgørelse"
    assert "BEK 1 af 2026-01-15" == version

    anchors = [p.anchor for p in paras]
    assert anchors == ["p1", "p2-stk1", "p2-stk2"]

    assert paras[0].chapter.startswith("Kapitel 1")
    assert paras[0].heading == "Formål"
    assert "fastsætter regler om test" in paras[0].text

    # Numbered list items are merged into the Stk body.
    p2_stk1 = paras[1]
    assert "1) at blive hørt og" in p2_stk1.text
    assert "2) at få begrundelse." in p2_stk1.text

    # Stk 2 keeps its own label.
    p2_stk2 = paras[2]
    assert p2_stk2.text.startswith("Stk. 2.")
    assert p2_stk2.heading is None  # heading only on first stk
