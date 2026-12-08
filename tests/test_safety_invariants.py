"""
Safety invariants: no consequential action without explicit operator authorisation, and no
back-door state changes that skip the transition table.
"""
import pytest

from backend.agents.coordination_agent import coordination_agent
from backend.core.orchestrator import VALID_TRANSITIONS, orchestrator
from backend.core.persistence import db_engine
from backend.models.enums import ActionStatus, IncidentState


def new_incident_with_action(state=IncidentState.OPERATOR_REVIEW, key=None):
    inc = orchestrator.create_incident("Road Accident", "en")
    inc.state = state
    db_engine.save_incident(inc)
    act = coordination_agent.create_action_proposal(inc, "DISPATCH_EMS", "108", custom_idempotency_key=key)
    return db_engine.get_incident(inc.incident_id), act


def test_proposal_is_not_sent_until_an_operator_approves():
    inc, act = new_incident_with_action()
    assert act.status == ActionStatus.CREATED and act.operator_approved is False
    assert act.transmitted_at is None


def test_agency_cannot_acknowledge_an_unapproved_action():
    inc, act = new_incident_with_action()
    with pytest.raises(ValueError, match="approv"):
        orchestrator.simulate_agency_acknowledgment(inc.incident_id, act.action_id)
    assert db_engine.get_incident(inc.incident_id).state != IncidentState.ACKNOWLEDGED


def test_approval_sends_exactly_once_and_cannot_regress_an_acknowledged_action():
    inc, act = new_incident_with_action()
    orchestrator.operator_approve_action(inc.incident_id, act.action_id, "Op-1")
    orchestrator.simulate_agency_acknowledgment(inc.incident_id, act.action_id)
    with pytest.raises(ValueError, match="already|status"):
        orchestrator.operator_approve_action(inc.incident_id, act.action_id, "Op-2")
    stored = db_engine.get_incident(inc.incident_id).coordination_actions[0]
    assert stored.status == ActionStatus.ACKNOWLEDGED          # was silently reset to SENT before the fix


@pytest.mark.parametrize("state", [IncidentState.CLOSED, IncidentState.RESOLUTION_REVIEW, IncidentState.ACTIVE_MONITORING])
def test_cannot_dispatch_on_a_closed_or_post_dispatch_incident(state):
    inc, act = new_incident_with_action(state=IncidentState.OPERATOR_REVIEW)
    stale = db_engine.get_incident(inc.incident_id)
    stale.state = state
    db_engine.save_incident(stale)
    with pytest.raises(ValueError, match="state"):
        orchestrator.operator_approve_action(inc.incident_id, act.action_id, "Op-1")


def test_approval_follows_legal_transitions_only():
    inc, act = new_incident_with_action(state=IncidentState.RECEIVED)
    orchestrator.operator_approve_action(inc.incident_id, act.action_id, "Op-1")
    events = [e for e in db_engine.get_events(inc.incident_id) if e.event_type == "STATE_CHANGE"]
    for e in events:
        assert IncidentState(e.details["to_state"]) in VALID_TRANSITIONS[IncidentState(e.details["from_state"])]
    assert db_engine.get_incident(inc.incident_id).state == IncidentState.ESCALATION_SENT


@pytest.mark.parametrize("state", [IncidentState.CLOSED, IncidentState.ACKNOWLEDGED, IncidentState.ASSIGNED])
def test_ai_failure_does_not_pull_a_dispatched_or_closed_incident_backwards(state):
    inc = orchestrator.create_incident("Road Accident", "en")
    inc.state = state
    db_engine.save_incident(inc)
    out = orchestrator.handle_ai_service_failure(inc.incident_id, "voice_agent", "timeout")
    if IncidentState.OPERATOR_REVIEW in VALID_TRANSITIONS[state]:
        assert out.state == IncidentState.OPERATOR_REVIEW
    else:
        assert out.state == state                                   # preserved, failure still logged
    assert any(e.event_type == "AI_SERVICE_FAILURE" for e in db_engine.get_events(inc.incident_id))


def test_duplicate_proposal_is_blocked_and_logged():
    inc, a1 = new_incident_with_action(key="KEY-DUP-1")
    a2 = coordination_agent.create_action_proposal(inc, "DISPATCH_EMS", "108", custom_idempotency_key="KEY-DUP-1")
    assert a1.action_id == a2.action_id
    assert any(e.event_type == "DUPLICATE_PREVENTED" for e in db_engine.get_events(inc.incident_id))
