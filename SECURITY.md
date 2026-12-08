# Security

RESQ 4.0 is a **research prototype and not a certified emergency system**. Do not connect it to live emergency services.

## Checklist (honest status)
| Control | Status |
|---|---|
| State-changing endpoints require a key (`RESQ_OPERATOR_KEY`, header `X-Operator-Key`) | ✅ when the variable is set; **open in development mode when unset** |
| Every POST route is covered by that gate | ✅ tested (`tests/test_auth_and_cors.py`) |
| CORS closed by default; opt in via `RESQ_CORS_ORIGINS` | ✅ |
| Secrets kept out of git (`.env` ignored, secret scan in CI) | ✅ |
| Dispatch needs explicit operator approval | ✅ tested |
| **Per-operator identity** | ❌ one shared key; `operator_id` in requests is **self-asserted**, so audit entries prove a key was held, not who held it |
| **TLS** | ❌ none; run behind a TLS-terminating proxy |
| **Encryption at rest** | ❌ incident text and the SQLite file are plaintext |
| **PII redaction in logs** | ❌ not implemented; avoid real caller data |
| Rate limiting | ❌ none |
| **PII on the SSE stream** | ❌ `GET /api/events/stream` broadcasts full incident records (raw transcripts, phone if set) to any subscriber and GET routes are not gated; do not run with real caller data |
| **LLM data egress** (`RESQ_EXTRACTOR=llm`) | ⚠️ transcripts are sent to an external API after phone/e-mail redaction only. Names and addresses are **not** redacted. Do not enable with real caller data without a data-processing agreement |
| LLM output cannot trigger actions or set coordinates | ✅ strict schema (`extra=forbid`), validator, tested incl. a model that obeys an injected instruction |
| Uploaded audio | ✅ 10 MB limit, extension allow-list, temp file deleted after transcription; ❌ no malware scanning |
| Dependency pinning | ✅ `requirements.txt` pins versions |

## Reporting
Open a private security advisory on the GitHub repository.
