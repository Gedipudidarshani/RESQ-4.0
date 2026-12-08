"""Orchestrator state machine: every transition is either legal or rejected."""
import itertools

import pytest

from backend.core.orchestrator import VALID_TRANSITIONS, orchestrator
from backend.core.persistence import db_engine
from backend.models.enums import IncidentState

STATES = list(IncidentState)


def incident_in(state: IncidentState):
    inc = orchestrator.create_incident("Road Accident", "en")
    inc.state = state                      # arrange: place the incident directly in `state`
    db_engine.save_incident(inc)
    return inc


def test_transition_table_covers_every_state_and_targets_are_real_states():
    assert set(VALID_TRANSITIONS) == set(STATES)
    for targets in VALID_TRANSITIONS.values():
        assert set(targets) <= set(STATES)


@pytest.mark.parametrize("src,dst", [(s, d) for s, ds in VALID_TRANSITIONS.items() for d in ds])
def test_every_legal_transition_is_accepted(src, dst):
    inc = incident_in(src)
    assert orchestrator.transition_state(inc.incident_id, dst, "test", "legal").state == dst


@pytest.mark.parametrize(
    "src,dst",
    [(s, d) for s, d in itertools.product(STATES, STATES) if d != s and d not in VALID_TRANSITIONS[s]],
)
def test_every_illegal_transition_is_rejected_and_state_unchanged(src, dst):
    inc = incident_in(src)
    with pytest.raises(ValueError, match="Illegal state transition"):
        orchestrator.transition_state(inc.incident_id, dst, "test", "illegal")
    assert db_engine.get_incident(inc.incident_id).state == src


def test_unknown_incident_is_an_error():
    with pytest.raises(ValueError, match="not found"):
        orchestrator.transition_state("INC-DOES-NOT-EXIST", IncidentState.CLOSED, "t", "r")
