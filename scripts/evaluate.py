"""
Evaluate an extractor on the labelled call set.

    python scripts/evaluate.py --extractor keyword --split test
    ANTHROPIC_API_KEY=... python scripts/evaluate.py --extractor llm --split test

Writes results/eval_<extractor>_<split>.json. The `llm` extractor REQUIRES a real API key and a real model call;
without one this script exits with an error instead of producing numbers. Nothing here fabricates a result.
Calls are synthetic and author-labelled (see data/eval_calls/LABELLING.md), not recordings of real emergencies.
"""
import argparse
import json
import os
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
# Evaluation must never touch a developer's real incident database.
os.environ.setdefault("RESQ_DB_PATH", os.path.join(tempfile.mkdtemp(prefix="resq-eval-"), "eval.db"))

from backend.extraction.metrics import score  # noqa: E402


def load_calls(split: str):
    rows = [json.loads(line) for line in (ROOT / "data" / "eval_calls" / "calls.jsonl").read_text(encoding="utf-8").splitlines() if line]
    return [r for r in rows if split == "all" or r["split"] == split]


def predict_keyword(calls):
    """The ORIGINAL rule-based voice agent, unmodified."""
    from backend.agents.voice_agent import voice_agent
    from backend.core.orchestrator import orchestrator
    out = {}
    for c in calls:
        inc = orchestrator.create_incident("Other Emergency", c["language"])
        inc = voice_agent.process_utterance(inc, c["text"], "ta" if c["language"].startswith("ta") else "en")
        count = inc.fields["affected_count"].current_value if "affected_count" in inc.fields else None
        out[c["id"]] = {"category": inc.category.value, "casualty_reported": "reported_injuries" in inc.fields,
                        "affected_count": count, "caller_is_remote": bool(inc.locations.is_separated)}
    return out


def predict_llm(calls):
    from backend.extraction.client import AnthropicClient
    from backend.extraction.pipeline import ExtractionPipeline
    if not os.environ.get("ANTHROPIC_API_KEY"):
        sys.exit("ANTHROPIC_API_KEY is not set: refusing to produce LLM results without a real model call.")
    pipe = ExtractionPipeline(AnthropicClient())
    out = {}
    for c in calls:
        res = pipe.extract_only(c["text"], c["language"])
        out[c["id"]] = res
    return out


EXTRACTORS = {"keyword": predict_keyword, "llm": predict_llm}


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--extractor", choices=sorted(EXTRACTORS), required=True)
    ap.add_argument("--split", choices=["dev", "test", "all"], default="test")
    ap.add_argument("--out", default=None)
    args = ap.parse_args()
    calls = load_calls(args.split)
    result = score(calls, EXTRACTORS[args.extractor](calls))
    result.update({"extractor": args.extractor, "split": args.split,
                   "data_note": "synthetic, author-labelled calls; not real emergencies; not independently adjudicated"})
    out = Path(args.out or ROOT / "results" / f"eval_{args.extractor}_{args.split}.json")
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(result, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(f"{args.extractor} on {args.split} (n={result['n_calls']}); every call fully correct: "
          f"{result['all_fields_correct']['correct']}/{result['all_fields_correct']['n']} "
          f"95% CI {result['all_fields_correct']['ci95']}")
    for f, v in result["per_field"].items():
        print(f"  {f:18s} {v['correct']:>2}/{v['n']}  {v['accuracy']:.0%}  95% CI {v['ci95']}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
