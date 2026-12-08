"""The labelled set, the harness, and the committed results must stay honest and consistent."""
import json
import subprocess
import sys
from collections import Counter
from pathlib import Path

import pytest

from backend.extraction.metrics import FIELDS, score
from backend.extraction.schema import CATEGORIES

ROOT = Path(__file__).resolve().parents[1]
CALLS = [json.loads(line) for line in (ROOT / "data" / "eval_calls" / "calls.jsonl").read_text(encoding="utf-8").splitlines() if line]


def test_label_set_is_well_formed_and_the_splits_are_disjoint():
    ids = [c["id"] for c in CALLS]
    assert len(ids) == len(set(ids))
    assert Counter(c["split"] for c in CALLS) == {"dev": 24, "test": 34}
    assert {c["language"] for c in CALLS} == {"en", "ta", "ta-en"}
    texts = [c["text"] for c in CALLS]
    assert len(texts) == len(set(texts)), "a call text appears twice (dev/test leakage)"
    for c in CALLS:
        assert c["labels"]["category"] in CATEGORIES
        assert set(c["labels"]) == set(FIELDS)
        assert isinstance(c["labels"]["casualty_reported"], bool) and isinstance(c["labels"]["caller_is_remote"], bool)


def test_label_logic_is_internally_consistent():
    for c in CALLS:
        n = c["labels"]["affected_count"]
        assert n is None or 0 < n <= 500
        if c["labels"]["casualty_reported"] and n is not None:
            assert n >= 1


def test_the_test_split_covers_every_category_and_language():
    test = [c for c in CALLS if c["split"] == "test"]
    assert {c["labels"]["category"] for c in test} == set(CATEGORIES)
    assert {c["language"] for c in test} == {"en", "ta", "ta-en"}


def test_scoring_with_a_perfect_and_an_empty_predictor():
    perfect = {c["id"]: dict(c["labels"]) for c in CALLS}
    assert score(CALLS, perfect)["all_fields_correct"]["accuracy"] == 1.0
    assert score(CALLS, {})["all_fields_correct"]["correct"] == 0     # a missing prediction is wrong, never skipped


def test_committed_keyword_baseline_is_exactly_what_the_code_produces():
    committed = json.loads((ROOT / "results" / "eval_keyword_test.json").read_text(encoding="utf-8"))
    from scripts import evaluate as ev
    fresh = score(ev.load_calls("test"), ev.predict_keyword(ev.load_calls("test")))
    assert committed["per_field"] == fresh["per_field"]
    assert committed["errors"] == fresh["errors"]


def test_baseline_failure_mode_is_documented_and_real():
    """Every category error of the rule-based agent is 'filed as Road Accident'."""
    committed = json.loads((ROOT / "results" / "eval_keyword_test.json").read_text(encoding="utf-8"))
    assert committed["category_confusions"], "baseline should have category errors"
    assert all(k.endswith("-> Road Accident") for k in committed["category_confusions"])


def test_llm_evaluation_refuses_to_run_without_a_key_and_writes_nothing(tmp_path):
    out = tmp_path / "x.json"
    env = {k: v for k, v in __import__("os").environ.items() if k != "ANTHROPIC_API_KEY"}
    r = subprocess.run([sys.executable, "scripts/evaluate.py", "--extractor", "llm", "--split", "test", "--out", str(out)],
                       cwd=ROOT, capture_output=True, text=True, env=env)
    assert r.returncode != 0 and not out.exists()
    assert "ANTHROPIC_API_KEY" in (r.stderr + r.stdout) or "anthropic" in (r.stderr + r.stdout).lower()


def test_no_committed_result_claims_an_llm_number_without_a_real_run():
    assert not list((ROOT / "results").glob("eval_llm_*.json")), (
        "an LLM result file exists; it must come from scripts/evaluate.py with a real key (delete this guard when it does)")


@pytest.mark.parametrize("name", ["calls.jsonl"])
def test_label_file_is_utf8_with_real_tamil(name):
    text = (ROOT / "data" / "eval_calls" / name).read_text(encoding="utf-8")
    assert any("஀" <= ch <= "௿" for ch in text)             # Tamil block present, not mojibake


def test_evaluation_doc_quotes_exactly_the_committed_results():
    doc = (ROOT / "docs" / "EVALUATION.md").read_text(encoding="utf-8")
    res = json.loads((ROOT / "results" / "eval_keyword_test.json").read_text(encoding="utf-8"))
    for v in list(res["per_field"].values()) + [res["all_fields_correct"]]:
        assert f"{v['correct']}/{v['n']}" in doc
    asr = json.loads((ROOT / "results" / "asr_smoke.json").read_text(encoding="utf-8"))
    assert str(asr["mean_wer"]) in doc and f"n = {asr['n']}" in doc


def test_provenance_of_the_labels_is_stated_honestly():
    doc = (ROOT / "docs" / "EVALUATION.md").read_text(encoding="utf-8")
    guide = (ROOT / "data" / "eval_calls" / "LABELLING.md").read_text(encoding="utf-8")
    for text in (doc, guide):
        assert "AI coding assistant" in text and "synthetic" in text
    assert "NOT MEASURED" in doc
