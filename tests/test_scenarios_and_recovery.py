"""The 10 required scenarios, each asserted individually, plus restart recovery."""
import pytest

from backend.core.orchestrator import orchestrator
from backend.core.persistence import db_engine
from backend.data.test_scenarios import SCENARIO_DEFINITIONS, run_all_scenarios


@pytest.fixture(scope="module")
def scenario_results():
    return run_all_scenarios()["results"]


def test_there_are_exactly_ten_scenarios(scenario_results):
    assert len(SCENARIO_DEFINITIONS) == 10 and len(scenario_results) == 10


@pytest.mark.parametrize("idx", range(10))
def test_scenario_passes(scenario_results, idx):
    r = scenario_results[idx]
    assert r.get("passed"), f"{r.get('title')}: {r.get('details', r.get('error'))}"


def test_incident_survives_a_simulated_restart():
    inc = orchestrator.create_incident("Fire Hazard", "ta")
    db_engine.simulate_backend_restart()
    restored = db_engine.get_incident(inc.incident_id)
    assert restored is not None and restored.is_recovered_session is True
    assert restored.category.value == "Fire Hazard" and restored.language == "ta"
