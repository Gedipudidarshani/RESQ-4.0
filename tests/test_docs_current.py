import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))


def test_api_reference_matches_the_real_routes():
    from gen_api_docs import render
    committed = (ROOT / "docs" / "API.md").read_text(encoding="utf-8").replace("\r\n", "\n")
    assert committed == render(), "docs/API.md is stale: run `python scripts/gen_api_docs.py`"
