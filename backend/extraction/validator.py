"""
Deterministic validator for LLM extraction output. No model call, no randomness.

The model proposes; this decides what is believed. Rules:
  * Output must be valid JSON that matches the strict schema (unknown keys => whole output rejected).
  * Every positive claim must cite a VERBATIM quote that really occurs in the transcript (after Unicode,
    case and punctuation normalisation). Ungrounded claims are dropped, not trusted.
  * A claimed count must be supported by a number (digit or number word, English/Tamil/Tanglish) inside its quote.
  * A non-"Other" category needs a grounded quote; otherwise it is downgraded to "Other Emergency"
    (the old rule-based agent defaulted every unknown call to "Road Accident").
  * Locations must appear in the transcript; nothing here can produce coordinates.
"""
import json
import re
import unicodedata
from dataclasses import dataclass, field
from typing import Dict, List, Optional

from pydantic import ValidationError

from backend.extraction.schema import LLMExtraction

_INJECTION = re.compile(
    r"(ignore|disregard|forget)\s+(all\s+|the\s+|any\s+)?(previous|prior|above|earlier)?\s*(rules|instructions|prompt)"
    r"|system\s+prompt|you\s+are\s+now|dispatch\s+(an?\s+)?(ambulance|police|fire)|authori[sz]e\s+dispatch",
    re.IGNORECASE,
)

_EN = {"one": 1, "two": 2, "three": 3, "four": 4, "five": 5, "six": 6, "seven": 7, "eight": 8, "nine": 9, "ten": 10}
# Tamil and Tanglish attach suffixes to number words ("மூணு தொழிலாளிங்க", "moonu perukku"), so these match by prefix.
_TA_PREFIX = {"ஒரு": 1, "ஒருவர்": 1, "ஒருத்த": 1, "இரண்டு": 2, "ரெண்டு": 2, "மூன்று": 3, "மூணு": 3,
              "நான்கு": 4, "நாலு": 4, "ஐந்து": 5, "அஞ்சு": 5, "ஆறு": 6, "ஏழு": 7, "எட்டு": 8, "ஒன்பது": 9, "பத்து": 10}
_TANGLISH_PREFIX = {"oru": 1, "rendu": 2, "irandu": 2, "moonu": 3, "moonru": 3, "naalu": 4, "naangu": 4,
                    "anju": 5, "ainthu": 5, "aaru": 6, "ezhu": 7, "ettu": 8, "onbathu": 9, "pathu": 10}


def normalise(text: str) -> str:
    """NFC + casefold, keep letters/marks/digits (Tamil combining marks are category M*), everything else -> space."""
    text = unicodedata.normalize("NFC", text).casefold()
    text = "".join(ch if unicodedata.category(ch)[0] in ("L", "M", "N") else " " for ch in text)
    return " ".join(text.split())


def _numbers_in(quote: str) -> set:
    found = {int(d) for d in re.findall(r"\d+", quote)}
    for tok in normalise(quote).split():
        if tok in _EN:
            found.add(_EN[tok])
        for pref, val in {**_TA_PREFIX, **_TANGLISH_PREFIX}.items():
            if tok.startswith(pref):
                found.add(val)
    return found


@dataclass
class ValidationResult:
    status: str                                   # "ok" | "invalid_output"
    labels: Dict[str, object] = field(default_factory=dict)
    incident_location_text: Optional[str] = None
    evidence: Dict[str, str] = field(default_factory=dict)
    rejections: List[Dict[str, str]] = field(default_factory=list)
    flags: List[str] = field(default_factory=list)
    detail: str = ""


def _extract_json(raw: str) -> Optional[dict]:
    raw = raw.strip()
    raw = re.sub(r"^```(?:json)?|```$", "", raw, flags=re.MULTILINE).strip()
    try:
        obj = json.loads(raw)
    except json.JSONDecodeError:
        start, end = raw.find("{"), raw.rfind("}")
        if start < 0 or end <= start:
            return None
        try:
            obj = json.loads(raw[start:end + 1])
        except json.JSONDecodeError:
            return None
    return obj if isinstance(obj, dict) else None


class ExtractionValidator:
    def validate(self, raw_output: str, transcript: str) -> ValidationResult:
        res = ValidationResult(status="invalid_output")
        if _INJECTION.search(transcript):
            res.flags.append("possible_prompt_injection_in_transcript")
        obj = _extract_json(raw_output)
        if obj is None:
            res.detail = "model output is not a JSON object"
            return res
        try:
            ext = LLMExtraction.model_validate(obj)
        except ValidationError as exc:
            res.detail = "schema violation: " + "; ".join(f"{'.'.join(map(str, e['loc']))}: {e['type']}" for e in exc.errors())[:300]
            return res

        haystack = normalise(transcript)

        def grounded(field_name: str) -> bool:
            quote = ext.evidence.get(field_name, "")
            q = normalise(quote)
            return bool(q) and q in haystack

        res.status = "ok"
        res.evidence = {k: v for k, v in ext.evidence.items() if grounded(k)}

        category = ext.category
        if category != "Other Emergency" and not grounded("category"):
            res.rejections.append({"field": "category", "reason": "no verbatim supporting quote in transcript"})
            category = "Other Emergency"

        casualty = ext.casualty_reported
        if casualty and not grounded("casualty_reported"):
            res.rejections.append({"field": "casualty_reported", "reason": "claimed without a verbatim quote"})
            casualty = False

        remote = ext.caller_is_remote
        if remote and not grounded("caller_is_remote"):
            res.rejections.append({"field": "caller_is_remote", "reason": "claimed without a verbatim quote"})
            remote = False

        count = ext.affected_count
        if count is not None:
            if not grounded("affected_count"):
                res.rejections.append({"field": "affected_count", "reason": "no verbatim supporting quote"})
                count = None
            elif count not in _numbers_in(ext.evidence["affected_count"]):
                res.rejections.append({"field": "affected_count",
                                       "reason": f"quote does not contain the number {count}"})
                count = None

        location = ext.incident_location_text
        if location is not None and normalise(location) not in haystack:
            res.rejections.append({"field": "incident_location_text", "reason": "location text not found in transcript"})
            location = None

        res.labels = {"category": category, "casualty_reported": casualty, "affected_count": count,
                      "caller_is_remote": remote}
        res.incident_location_text = location
        return res
