"""Minimal PII redaction applied before any transcript leaves the process (to an external LLM) or reaches a log."""
import re

_PHONE = re.compile(r"(?<!\d)(?:\+?91[\s-]?)?[6-9]\d{4}[\s-]?\d{5}(?!\d)")
_EMAIL = re.compile(r"[\w.+-]+@[\w-]+\.[\w.-]+")


def redact_pii(text: str) -> str:
    """Replace Indian mobile numbers and e-mail addresses. Names are NOT detected: treat transcripts as sensitive."""
    return _EMAIL.sub("[EMAIL]", _PHONE.sub("[PHONE]", text))
