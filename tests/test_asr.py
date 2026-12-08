"""ASR endpoint contract (with a stand-in recogniser) plus one real-Whisper test that runs only if installed."""
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

import backend.main as main
from backend.asr.whisper_asr import ASRResult, ASRUnavailable, wer
from backend.core.orchestrator import orchestrator

client = TestClient(main.app)
DATA = Path(__file__).parent / "data"


class StandInASR:
    """TEST DOUBLE returning a fixed transcript. Not evidence about speech-recognition accuracy."""
    LOW_CONFIDENCE_LOGPROB = -1.0

    def __init__(self, text="A lorry hit a bike near the signal. The rider is not moving.", logprob=-0.2):
        self.text, self.logprob = text, logprob

    def transcribe(self, path, language=None):
        return ASRResult(text=self.text, language=language or "en", duration_s=3.0, avg_logprob=self.logprob, model="stand-in")


def new_incident():
    return orchestrator.create_incident("Other Emergency", "en").incident_id


def post_audio(iid, name="call.wav", data=b"RIFFxxxx", language="en"):
    return client.post(f"/api/incidents/{iid}/audio", files={"file": (name, data)}, data={"language": language})


def test_wer_hand_computed():
    assert wer("a b c d", "a b c d") == 0.0
    assert wer("a b c d", "a x c") == pytest.approx(0.5)          # one substitution + one deletion over 4 words
    assert wer("Hello, World!", "hello world") == 0.0              # case and punctuation ignored
    assert wer("", "") == 0.0 and wer("", "x") == 1.0


def test_unsupported_audio_type_is_415(monkeypatch):
    assert post_audio(new_incident(), name="call.exe").status_code == 415


def test_empty_and_oversized_audio_rejected(monkeypatch):
    iid = new_incident()
    assert post_audio(iid, data=b"").status_code == 400
    monkeypatch.setattr(main, "MAX_AUDIO_BYTES", 10)
    assert post_audio(iid, data=b"x" * 11).status_code == 413


def test_unknown_incident_is_404():
    assert post_audio("INC-NOPE").status_code == 404


def test_asr_not_installed_is_a_clear_501(monkeypatch):
    def boom():
        raise ASRUnavailable("faster-whisper is not installed")
    monkeypatch.setattr(main, "get_asr", boom)
    r = post_audio(new_incident())
    assert r.status_code == 501 and "unavailable" in r.json()["detail"].lower()


def test_no_speech_is_422(monkeypatch):
    monkeypatch.setattr(main, "get_asr", lambda: StandInASR(text=""))
    assert post_audio(new_incident()).status_code == 422


def test_successful_audio_intake_runs_the_extraction_path(monkeypatch):
    monkeypatch.setattr(main, "get_asr", lambda: StandInASR())
    body = post_audio(new_incident()).json()
    assert body["transcript"].startswith("A lorry hit a bike")
    assert body["incident"]["category"] == "Road Accident"
    assert body["asr"]["note"] == "draft transcript; a human confirms it"


def test_low_asr_confidence_adds_an_operator_warning(monkeypatch):
    monkeypatch.setattr(main, "get_asr", lambda: StandInASR(logprob=-1.8))
    recs = post_audio(new_incident()).json()["incident"]["reasoning"]["operator_action_recommendations"]
    assert any("speech-recognition confidence" in r for r in recs)


def test_audio_route_requires_the_operator_key_when_configured(monkeypatch):
    monkeypatch.setenv("RESQ_OPERATOR_KEY", "k3y")
    assert post_audio(new_incident()).status_code == 401


def test_real_whisper_on_bundled_synthetic_speech():
    """Runs only where faster-whisper is installed (the model is downloaded on first use). Clean synthetic English only."""
    pytest.importorskip("faster_whisper")
    from backend.asr.whisper_asr import WhisperASR
    try:
        asr = WhisperASR("tiny")
    except ASRUnavailable as exc:
        pytest.skip(str(exc))
    res = asr.transcribe(str(DATA / "sample_fire.wav"), "en")
    assert wer("There is a fire in a shop near the market. Smoke is coming out and two people are trapped inside.",
               res.text) < 0.25
    assert "fire" in res.text.lower()
