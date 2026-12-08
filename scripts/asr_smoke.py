"""
ASR smoke test on the bundled SYNTHETIC English speech (Windows SAPI voices, 16 kHz mono).

    python scripts/asr_smoke.py            # needs: pip install faster-whisper (downloads the model on first run)

Writes results/asr_smoke.json. This validates that the speech -> transcript -> extraction path works end to end.
It does NOT measure accuracy on Tamil, Tanglish, accented, noisy or telephone-band speech: n = 3 clean synthetic
English sentences cannot support any claim about real callers.
"""
import json
import os
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
os.environ.setdefault("RESQ_DB_PATH", os.path.join(tempfile.mkdtemp(prefix="resq-asr-"), "asr.db"))

SAMPLES = [
    ("sample_road_accident", "A lorry hit a bike near the Guindy signal. The rider is lying on the road and is not moving.",
     "Road Accident"),
    ("sample_fire", "There is a fire in a shop near the market. Smoke is coming out and two people are trapped inside.",
     "Fire Hazard"),
    ("sample_medical", "My father is having chest pain and he is sweating a lot. Please send an ambulance.",
     "Medical Emergency"),
]


def main() -> int:
    from backend.agents.voice_agent import voice_agent
    from backend.asr.whisper_asr import ASRUnavailable, WhisperASR, wer
    from backend.core.orchestrator import orchestrator
    try:
        asr = WhisperASR(os.environ.get("RESQ_ASR_MODEL", "tiny"))
    except ASRUnavailable as exc:
        print(f"ASR unavailable: {exc}")
        return 2
    rows = []
    for name, reference, expected in SAMPLES:
        res = asr.transcribe(str(ROOT / "tests" / "data" / f"{name}.wav"), "en")
        inc = voice_agent.process_utterance(orchestrator.create_incident("Other Emergency", "en"), res.text, "en")
        rows.append({"sample": name, "reference": reference, "transcript": res.text,
                     "wer": round(wer(reference, res.text), 3), "avg_logprob": res.avg_logprob,
                     "rule_based_category": inc.category.value, "expected_category": expected,
                     "category_ok": inc.category.value == expected})
        print(f"{name}: WER {rows[-1]['wer']:.2f}  category {inc.category.value} (expected {expected})")
    out = {"model": asr.model_size, "n": len(rows), "samples": rows,
           "mean_wer": round(sum(r["wer"] for r in rows) / len(rows), 3),
           "scope": "synthetic clean English speech only; not evidence about Tamil, Tanglish, accents, or phone-quality audio"}
    (ROOT / "results").mkdir(exist_ok=True)
    (ROOT / "results" / "asr_smoke.json").write_text(json.dumps(out, indent=2) + "\n", encoding="utf-8")
    print(f"mean WER {out['mean_wer']}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
