"""
Speech-to-text via faster-whisper (CTranslate2). Optional dependency: the rest of the app works without it.

Honest scope: accuracy on Tamil, code-mixed (Tanglish) and noisy telephone audio is NOT measured here. The bundled
smoke test uses clean synthetic English speech only. Treat every transcript as a draft that a human call-taker confirms.
"""
from dataclasses import dataclass
from typing import Optional


class ASRUnavailable(RuntimeError):
    """faster-whisper is not installed or the model could not be loaded."""


@dataclass
class ASRResult:
    text: str
    language: str
    duration_s: float
    avg_logprob: Optional[float]      # mean over segments; closer to 0 is more confident
    model: str


class WhisperASR:
    LOW_CONFIDENCE_LOGPROB = -1.0

    def __init__(self, model_size: str = "tiny", device: str = "cpu", compute_type: str = "int8"):
        try:
            from faster_whisper import WhisperModel
        except ImportError as exc:
            raise ASRUnavailable("faster-whisper is not installed (pip install faster-whisper)") from exc
        try:
            self._model = WhisperModel(model_size, device=device, compute_type=compute_type)
        except Exception as exc:  # download failure, unsupported device, ...
            raise ASRUnavailable(f"could not load Whisper model '{model_size}': {type(exc).__name__}") from exc
        self.model_size = model_size

    def transcribe(self, path: str, language: Optional[str] = None) -> ASRResult:
        """`language`: "en", "ta", or None to auto-detect ("ta-en" Tanglish speech should be passed as "ta")."""
        segments, info = self._model.transcribe(path, language=language, beam_size=5, vad_filter=True)
        segs = list(segments)
        text = " ".join(s.text.strip() for s in segs).strip()
        logprobs = [s.avg_logprob for s in segs if s.avg_logprob is not None]
        return ASRResult(text=text, language=info.language, duration_s=round(float(info.duration), 2),
                         avg_logprob=round(sum(logprobs) / len(logprobs), 3) if logprobs else None,
                         model=f"faster-whisper:{self.model_size}")


def wer(reference: str, hypothesis: str) -> float:
    """Word error rate via word-level Levenshtein distance (lower-cased, punctuation ignored)."""
    import re
    ref = re.sub(r"[^\w\s]", " ", reference.lower()).split()
    hyp = re.sub(r"[^\w\s]", " ", hypothesis.lower()).split()
    if not ref:
        return 0.0 if not hyp else 1.0
    prev = list(range(len(hyp) + 1))
    for i, r in enumerate(ref, 1):
        cur = [i]
        for j, h in enumerate(hyp, 1):
            cur.append(min(prev[j] + 1, cur[j - 1] + 1, prev[j - 1] + (r != h)))
        prev = cur
    return prev[-1] / len(ref)
