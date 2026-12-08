"""Pure evaluation maths (no I/O, no model code), so reported numbers cannot depend on the extractor."""
from __future__ import annotations

import math
from collections import defaultdict
from typing import Dict, Iterable, List, Tuple

FIELDS = ("category", "casualty_reported", "affected_count", "caller_is_remote")


def wilson_interval(successes: int, n: int, z: float = 1.96) -> Tuple[float, float]:
    """95% Wilson score interval. Preferred over the normal approximation for small n and for p near 0 or 1
    (30 correct out of 30 is NOT 100% +/- 0; its interval starts near 0.89)."""
    if n == 0:
        return (0.0, 1.0)
    p = successes / n
    denom = 1 + z * z / n
    centre = (p + z * z / (2 * n)) / denom
    half = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / denom
    return (max(0.0, centre - half), min(1.0, centre + half))


def _cell(k: int, n: int) -> Dict[str, float]:
    lo, hi = wilson_interval(k, n)
    return {"correct": k, "n": n, "accuracy": round(k / n, 4) if n else None,
            "ci95": [round(lo, 4), round(hi, 4)]}


def score(calls: List[dict], predictions: Dict[str, dict]) -> dict:
    """`calls`: labelled records. `predictions`: id -> {field: value} (a missing id counts as all-wrong)."""
    by_lang: Dict[str, Dict[str, List[bool]]] = defaultdict(lambda: defaultdict(list))
    overall: Dict[str, List[bool]] = defaultdict(list)
    all_correct: List[bool] = []
    errors: List[dict] = []
    confusion: Dict[str, int] = defaultdict(int)
    for c in calls:
        pred = predictions.get(c["id"], {})
        ok_all = True
        for f in FIELDS:
            want, got = c["labels"][f], pred.get(f)
            ok = want == got
            overall[f].append(ok)
            by_lang[c["language"]][f].append(ok)
            if not ok:
                ok_all = False
                errors.append({"id": c["id"], "language": c["language"], "field": f, "expected": want, "got": got})
                if f == "category":
                    confusion[f"{want} -> {got}"] += 1
        all_correct.append(ok_all)
    return {
        "n_calls": len(calls),
        "per_field": {f: _cell(sum(v), len(v)) for f, v in overall.items()},
        "all_fields_correct": _cell(sum(all_correct), len(all_correct)),
        "per_language": {lang: {f: _cell(sum(v), len(v)) for f, v in d.items()} for lang, d in by_lang.items()},
        "category_confusions": dict(sorted(confusion.items(), key=lambda kv: -kv[1])),
        "errors": errors,
    }
