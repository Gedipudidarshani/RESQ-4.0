# Architecture

```mermaid
flowchart LR
    A[Caller audio] -.optional.-> W[Whisper ASR<br/>draft transcript]
    W -.-> U
    U[Caller utterance<br/>text, Tamil/English/Tanglish] --> V[Voice agent<br/>keyword + regex extraction]
    U -.optional RESQ_EXTRACTOR=llm.-> L[LLM extractor<br/>proposes JSON] -.-> G{Grounding validator<br/>verbatim quotes, strict schema}
    G -.valid.-> I
    G -.invalid / error.-> V
    V --> I[(Incident record<br/>SQLite)]
    I --> R[Reasoning agent<br/>completeness, contradictions,<br/>duplicate candidates]
    R --> O{Orchestrator<br/>state machine}
    O --> C[Coordination agent<br/>dispatch PROPOSALS]
    C --> ID[Idempotency manager]
    ID --> H[/Human operator approves/]
    H --> O
    O --> T[(Immutable timeline events)]
    O --> D[Operator dashboard<br/>SSE updates]
    Rec[Recovery agent] --> I
```

**Golden rule (enforced and tested):** agents *propose*, the orchestrator *validates*, and a human *authorises*.
`tests/test_safety_invariants.py` checks that an agency cannot acknowledge an unapproved action and that an acknowledged
action cannot be re-sent.

## Incident states
`RECEIVED → INFORMATION_GATHERING → VALIDATION → OPERATOR_REVIEW → ESCALATION_PENDING → ESCALATION_SENT → ACKNOWLEDGED → ASSIGNED → ACTIVE_MONITORING → RESOLUTION_REVIEW → CLOSED`
(23 legal edges; the other 87 state pairs are rejected: `tests/test_state_machine.py`). `CLOSED` may be reopened to `OPERATOR_REVIEW`.

## Request flow (dispatch)
1. `POST /api/incidents` creates an incident; utterances are processed by the voice agent.
2. The reasoning agent scores completeness and flags missing/contradictory fields.
3. The coordination agent creates a **proposal** (`CREATED`) with an idempotency key; a duplicate key returns the original action.
4. An operator approves it: the orchestrator moves the incident to `ESCALATION_SENT` through legal transitions only and marks the action `SENT`.
5. Agency acknowledgement (simulated in this repo) is accepted only for an approved, sent action.

## What is not here
No audio capture or speech recognition, no LLM, no real agency messaging (Telegram or otherwise). See the README scope table.
