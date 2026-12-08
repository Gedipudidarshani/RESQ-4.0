# Failure modes and recovery

| Failure | What the code does | Evidence | Gap |
|---|---|---|---|
| Caller disconnects | Incident is kept, `connection_state = DISCONNECTED`, missing fields flagged, state moved to `OPERATOR_REVIEW` if still early | scenario 5 | none known |
| An agent crashes / times out | `handle_ai_service_failure` records the failure, marks the field uncertain, hands over to a human **only along a legal transition** (a closed or dispatched incident is not pulled backwards) | `test_ai_failure_does_not_pull_a_dispatched_or_closed_incident_backwards` | no automatic retry |
| Backend restart | Incidents and actions are restored from SQLite and flagged `is_recovered_session` | scenario 9, `test_incident_survives_a_simulated_restart` | restart is *simulated* in tests, not a real process kill |
| Duplicate dispatch request | The idempotency key returns the original action and logs `DUPLICATE_PREVENTED` | scenario 7, `test_duplicate_proposal_is_blocked_and_logged` | keys are caller-supplied or derived per incident+action type |
| Re-approving an action | Rejected with an error unless it is `CREATED/QUEUED/RETRY_SCHEDULED` | `test_approval_sends_exactly_once...` | |
| Lyzr integration unavailable | Starts and runs with a local fallback | commit "Make Lyzr integration optional" | |
| **SQLite file unreadable / disk full** | **Not handled.** The error propagates as a 500 | | needs retry/alerting |
| **Agency never acknowledges** | **Not handled.** Acknowledgement is simulated; no timeout or escalation | | needs a timer and retry policy |
| Wrong or conflicting caller information | Contradictions are flagged for the operator, never auto-resolved | scenario 4 | keyword-based detection only |
