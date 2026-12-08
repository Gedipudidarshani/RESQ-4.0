# RESQ 4.0: Failure-Aware Agentic Emergency Intelligence & Incident Continuity Platform

> **Tagline:** Listen. Understand. Validate. Recover. Coordinate. Escalate. Learn.  
> **Domain:** Agentic AI | Emergency Technology | Voice AI | Multimodal Intelligence | Intelligent Incident Management  
> **Project Type:** AI-Powered, Multi-Agent, Failure-Resilient Emergency Intake & Incident Continuity Platform  
> **Status:** Research prototype · 10 scripted scenarios + state-machine/safety tests pass in CI · not a certified emergency system

[![CI](https://github.com/Gedipudidarshani/RESQ-4.0/actions/workflows/ci.yml/badge.svg)](https://github.com/Gedipudidarshani/RESQ-4.0/actions/workflows/ci.yml)

## What this repository is, and is not

| It **is** | It is **not** (in this repository) |
| :--- | :--- |
| A FastAPI incident-continuity engine: SQLite persistence, an incident state machine, idempotent dispatch proposals, operator authorisation, provenance history, restart recovery, an audit timeline | A *validated* speech/LLM system. The default "Voice Agent" matches **keywords on text**. An **optional** Whisper audio path and an **optional** grounded-LLM extractor now exist (see [Evaluation](docs/EVALUATION.md)); the LLM extractor's accuracy is **NOT MEASURED** (no API key was available) and Whisper was tested only on clean synthetic English |
| A rule-based extractor that separates caller location from incident location and marks landmarks `UNCERTAIN` | A Gemini system. LLM extraction targets the Anthropic API behind a deterministic validator; `Gemini` appears only in the landmark name "Gemini Circle Bridge" |
| Duplicate-report detection by Haversine distance (≤ 2.5 km), category and landmark match | A Telegram/multi-agency messenger. No Telegram code exists; agency acknowledgement is simulated |
| Evaluated by 10 scripted scenarios and an exhaustive state-transition test | Evaluated on real calls. There are **58 synthetic, AI-written, unreviewed labelled calls** (34 held out). The rule-based baseline scores 3/34 fully correct (95% CI 3-23%); latency and real-call accuracy are not measured |

---

## 📌 Complete Master Specification
For the exhaustive 16-section technical document, data models, and benchmark matrices, see:  
👉 **[RESQ_4.0_COMPLETE_SPECIFICATION.md](./RESQ_4.0_COMPLETE_SPECIFICATION.md)**

---

## 🌐 Live System Endpoints
- **Operator Intelligence Dashboard:** [http://127.0.0.1:8000/](http://127.0.0.1:8000/)
- **Interactive Swagger REST API Docs:** [http://127.0.0.1:8000/docs](http://127.0.0.1:8000/docs)
- **Continuity Engine Health Check:** [http://127.0.0.1:8000/api/health](http://127.0.0.1:8000/api/health)

---

## 1. Executive Summary & Core Innovation

Emergency communication is rarely clean, complete, or continuous. When panic, language barriers, poor connectivity, or technical failures interrupt the call, critical emergency details are often lost or left in limbo.

**RESQ 4.0 reframes emergency response from a conversation that must complete successfully into a continuously maintained incident.**

```
                       [Caller Voice / Text / Audio]
                                       │
                                       ▼
                       ┌───────────────────────────────┐
                       │ Voice Intelligence Agent (1)  │ ◄── Tamil / English Intent & Entities
                       └───────────────┬───────────────┘
                                       │ Structured Draft Fields
                                       ▼
                       ┌───────────────────────────────┐
                       │  Central Orchestrator & Safety│ ◄── Authoritative State Machine & ACL
                       └───────┬───────────────┬───────┘
                               │               │
                      ┌────────▼────────┐     ┌▼────────────────────────┐
                      │Reasoning Agent(2)│     │ Coordination Agent (3)  │
                      │Urgency, Contra, │     │ Proposals, Idempotency  │
                      │Completeness, Sim│     └────────┬────────────────┘
                      └────────┬────────┘              │
                               │               ┌───────▼────────────────┐
                               │               │   Recovery Agent (4)   │
                               │               │ Replay, SQLite Durability│
                               │               └───────┬────────────────┘
                               ▼                       ▼
                     ┌───────────────────────────────────────────────────┐
                     │           Operator Intelligence Dashboard         │
                     │ Dual-Location • Provenance • Timeline • Controls │
                     └───────────────────────────────────────────────────┘
```

The system preserves all available information, records interruptions as trackable incident events, separates caller location from incident location, tracks provenance with confidence and verification status, restores incomplete workflows through durable ACID storage, and guarantees human-supervised coordination.

---

## Evaluation, LLM extraction and speech (new)

| | |
|---|---|
| **Labelled calls** | `data/eval_calls/calls.jsonl`: 58 synthetic calls (en / ta / Tanglish), 34 held out. Written and labelled by an AI assistant, **not yet reviewed by a human** ([guide](data/eval_calls/LABELLING.md)) |
| **Baseline (rule-based agent, frozen)** | category **47%** (95% CI 31-63%); every field correct on **3 of 34**. **All 18 category errors are "filed as Road Accident"** |
| **LLM extractor** (`RESQ_EXTRACTOR=llm`) | built behind a deterministic grounding validator, fail-closed fallback, PII redaction. **Accuracy NOT MEASURED** until run with a key: `python scripts/evaluate.py --extractor llm --split test` |
| **Speech** (`POST /api/incidents/{id}/audio`) | Whisper via faster-whisper. Smoke test on 3 clean synthetic English sentences: mean WER 0.017. **Tamil / noisy / phone audio untested** |

Full tables, definitions and limits: [docs/EVALUATION.md](docs/EVALUATION.md).

## Screenshots

Captured from the running app on **synthetic** data (a scripted Tamil utterance from a remote caller). Nothing here is a live emergency system.

| | |
|---|---|
| ![queue](docs/img/01-incident-queue.png) | ![detail](docs/img/02-incident-detail.png) |
| **Incident queue**: the incident enters `VALIDATION`; the landmark is `UNCERTAIN` | **Detail**: caller vs incident location kept separate, per-field provenance (`CALLER_REPORTED`), missing fields listed, immutable timeline |
| ![proposal](docs/img/03-dispatch-proposal.png) | ![scenarios](docs/img/04-scenarios.png) |
| **Dispatch proposal** stays `CREATED` with *Human Approval: PENDING* until an operator authorises it | **10 scripted scenarios**, all passing (n = 1 each, not a success rate) |

The evaluation tab reports only what is measured, and labels the rest **NOT MEASURED**:

![evaluation](docs/img/05-evaluation.png)

## 2. Specialized Multi-Agent Architecture

1. **Voice Intelligence Agent (Agent 1):**
   - Natural language and voice intake in **Tamil (தமிழ்)** and **English**.
   - Extracts structured fields: category, injuries, victim count, hazards, landmarks.
   - Detects when a caller is reporting remotely (e.g., *"நான் இங்க இல்ல, என் அலுவலகத்திலிருந்து பார்க்கிறேன்"*).
   - Generates adaptive follow-up questions to refine ambiguous landmarks without delaying human review.
   - *Restrictions:* Cannot unilaterally dispatch, assign resources, or elevate AI inferences to verified facts.

2. **Incident Reasoning Agent (Agent 2):**
   - Evaluates completeness score and flags missing critical fields (exact GPS, callback contact).
   - Explains urgency drivers (active bleeding, highway blockage, fire hazards).
   - Uncovers contradictions (e.g., caller says "no one hurt", then later "two people unconscious").
   - Discovers spatial/temporal candidate duplicate reports (without automatic merging).

3. **Coordination Agent (Agent 3):**
   - Formulates agency coordination proposals (108 EMS Ambulance, Traffic Police Patrol, Fire Rescue).
   - Tracks granular workflow status: `CREATED` → `QUEUED` → `SENT` → `ACKNOWLEDGED` → `ASSIGNED` → `FAILED`.
   - Prevents duplicate dispatches using cryptographic idempotency keys.

4. **Recovery Agent (Agent 4):**
   - Detects interrupted sessions, unacknowledged dispatches, and backend failures.
   - Reconciles state from durable SQLite storage upon restart.
   - Executes bounded, safe retries and alerts human operators when automated recovery cannot safely proceed.

5. **Central Orchestration & Safety Engine:**
   - Authoritative state machine controller enforcing transition safety.
   - Enforces the golden rule: **Agents propose; the orchestrator validates and controls execution.**
   - Requires explicit human operator authorization for all consequential coordination actions.

---

## 3. Dual-Location Intelligence & Verification Schema

RESQ 4.0 decouples where the caller is standing from where the emergency is occurring:

| Dimension | Caller Location | Incident Location |
|---|---|---|
| **Definition** | Where the reporting person is located | Where the incident actually occurred |
| **Example** | *"Calling from office building overlooking flyover"* | *"Anna Flyover / Gemini Circle Bridge"* |
| **Separation State** | `is_separated = True` | Rendered with separation vector on interactive map |
| **Verification States** | `CALLER_REPORTED`, `INDEPENDENTLY_VERIFIED` | `CALLER_REPORTED`, `INDEPENDENTLY_VERIFIED`, `AI_INFERRED_AWAITING_CONFIRMATION`, `UNCERTAIN`, `CONFLICTING`, `MISSING`, `UNAVAILABLE` |

> **Key Rule:** Approximate landmarks are marked `UNCERTAIN` and are **never** converted into verified GPS coordinates automatically.

---

## 4. Information Provenance: Confidence is Not Verification

Every extracted entity maintains:
- **Current Value:** The active value used for operational triage.
- **Original Reported Value:** Raw entity as stated by the caller.
- **Source:** `CALLER_VOICE`, `CALLER_TEXT`, `AI_EXTRACTION`, `OPERATOR_OVERRIDE`, `CROSS_REFERENCE`.
- **Timestamp & Extraction Method:** Exact ISO timestamp and model extraction pipeline.
- **Confidence:** Statistical model certainty (e.g., 94%).
- **Verification Status:** Factual validity tag (e.g., `CALLER_REPORTED` vs `INDEPENDENTLY_VERIFIED`).
- **Revision History:** Full audit trail tracking previous values, who updated them, and the required operational reason.

---

## 5. Ten Required Test Scenarios (scripted, n = 1 each)

Each scenario is one scripted input with assertions (`backend/data/test_scenarios.py`); each is also asserted individually in `tests/test_scenarios_and_recovery.py`. A pass shows the behaviour works on that input, not a success *rate*:

```
>>> Executing 10 Required Test Scenarios...
    Total Scenarios: 10
    Passed: 10 (100.0%)
      [PASS] Scenario 1: Normal Emergency Report
      [PASS] Scenario 2: Caller Reporting From Different Location (Dual-Location Split)
      [PASS] Scenario 3: Incomplete Landmark Description (Adaptive Follow-up Triggered)
      [PASS] Scenario 4: Contradictory Location / Injury Reports
      [PASS] Scenario 5: Caller Disconnection Interruption (State Persisted & Flagged)
      [PASS] Scenario 6: Multiple Simultaneous Incidents (Isolated IDs, No Cross-talk)
      [PASS] Scenario 7: Repeated Coordination Request (Idempotency Deduplication)
      [PASS] Scenario 8: Agent Service Failure Handling (Trapped Gracefully in OPERATOR_REVIEW)
      [PASS] Scenario 9: Backend Restart and State Recovery (Reconciled from SQLite)
      [PASS] Scenario 10: Operator Correction of Extracted Information (Audited Revision Trail)
```

---

## 6. Three-Minute Live Demonstration Plan (Section 15)

The interactive dashboard includes a one-click walkthrough of the 3-minute demonstration plan:

- **0:00–0:30 (Fragmented Report):** Simulated Tamil voice input: *"வணக்கம், அண்ணா மேம்பாலம் அருகே ஒரு பெரிய விபத்து. இரண்டு பேர் பலத்த காயமடைந்துள்ளனர்."*
- **0:30–0:55 (Dual-Location Split):** Caller clarifies: *"நான் இங்க இல்ல, என் அலுவலகத்திலிருந்து பார்க்கிறேன்."* RESQ splits Caller (Office) from Incident (Bridge) and flags incident location as `UNCERTAIN`.
- **0:55–1:20 (Adaptive Follow-up):** Voice Agent generates targeted clarification: *"அருகில் உள்ள முக்கிய கட்டிடம் அல்லது அடையாளத்தை கூற முடியுமா?"*
- **1:20–1:45 (Communication Failure):** Caller abruptly disconnects. Continuity Engine intercepts, persists snapshot to SQLite, and alerts Operator.
- **1:45–2:15 (Multi-Agent Coordination):** Reasoning Agent evaluates completeness and urgency; Coordination Agent proposes EMS 108 dispatch with unique idempotency key.
- **2:15–2:40 (Operator Dashboard):** Operator Priya inspects dual-location map, reviews provenance, and clicks "Authorize Dispatch". Simulated agency ACK is received.
- **2:40–3:00 (Recovery & Idempotency):** Duplicate dispatch is rejected; backend restart recovery restores all records with zero data loss.

---

## 7. Evaluation: what is measured, and what is not

`GET /api/evaluation/benchmarks` runs the scenarios live and returns the table below. An earlier version of this README
and API returned hard-coded percentages (96.8% intent accuracy, 0.32 s latency, baseline scores) that no code produced; they
were removed. No baseline system is implemented here, so baseline columns read "not run".

| Metric | Result | Evidence |
|---|---|---|
| Normal intake, location separation, UNCERTAIN landmark, contradiction flag | PASS (n = 1 each) | `tests/test_scenarios_and_recovery.py` |
| Disconnection, concurrent incidents, idempotency, AI-failure, restart recovery, operator override | PASS (n = 1 each) | same |
| Every legal state transition accepted / every illegal one rejected | 23 legal + 87 illegal state pairs, exhaustive | `tests/test_state_machine.py` |
| No agency acknowledgement or re-send without operator approval | enforced | `tests/test_safety_invariants.py` |
| Intent accuracy, field-extraction F1, latency, Tamil/English completion rate | **NOT MEASURED** | needs a labelled call set |

### Bugs found by the safety tests (fixed in this PR)
- `simulate_agency_acknowledgment` accepted an action **no operator had approved**.
- `operator_approve_action` forced `ESCALATION_SENT` from any state (including `CLOSED`) and could **reset an acknowledged action back to SENT**.
- `handle_ai_service_failure` moved incidents to `OPERATOR_REVIEW` from any state, bypassing the transition table.

---

## 8. Quickstart & Installation

### Requirements
- Python 3.10+ (Tested on Python 3.12)
- Dependencies: `fastapi`, `uvicorn`, `pydantic`, `python-multipart`, `httpx`

### 1. Launch the Server
```powershell
python run_server.py
```

### 2. Access the Operator Dashboard
- **Web Dashboard:** [http://127.0.0.1:8000/](http://127.0.0.1:8000/)
- **Interactive Swagger API Docs:** [http://127.0.0.1:8000/docs](http://127.0.0.1:8000/docs)
- **Health Check Endpoint:** [http://127.0.0.1:8000/api/health](http://127.0.0.1:8000/api/health)

### Documentation
[Architecture](docs/ARCHITECTURE.md) · [API reference (generated)](docs/API.md) · [Failure modes](docs/FAILURE_MODES.md) · [Security](SECURITY.md)

Set `RESQ_OPERATOR_KEY` to require `X-Operator-Key` on every state-changing request; set `RESQ_CORS_ORIGINS` to allow other origins.

### 3. Run Automated Tests
```powershell
pip install -r requirements.txt -r requirements-dev.txt
pytest
```
Tests use an isolated temporary database (`RESQ_DB_PATH`), never `resq_continuity.db`.

---

## 9. Safety, Governance & Responsible AI Disclaimers

1. **Human-in-the-Loop:** RESQ 4.0 is a decision-support and coordination prototype. It **does not autonomously dispatch** live emergency services, allocate emergency resources, or provide medical treatment advice.
2. **Confidence is not verification:** High LLM confidence is never equated with ground-truth verification.
3. **Disconnection is not termination:** A communication failure is an incident event, never an incident closure.

---

*"RESQ is not built only for conversations that succeed. It is built for emergencies where communication may fail, technology may fail, and the incident still matters."*
