"""The benchmark endpoint must report measurements, not constants."""
from fastapi.testclient import TestClient

from backend.main import app
from backend.services.evaluation_service import NOT_MEASURED_METRICS, evaluation_service

client = TestClient(app)


def test_every_row_is_measured_or_explicitly_not_measured():
    for row in evaluation_service.get_benchmark_comparison()["metrics"]:
        assert row["status"] in {"PASS", "FAIL", "NOT MEASURED"}
        assert row["resq_4"] in {"PASS", "FAIL", "NOT MEASURED"}


def test_no_fabricated_percentages_or_baseline_scores_survive():
    blob = str(evaluation_service.get_benchmark_comparison())
    for fabricated in ("96.8%", "88.6%", "72.4%", "0.32 sec", "94.2%", "98.9%", "99.4%"):
        assert fabricated not in blob


def test_unmeasured_metrics_are_never_reported_as_passing():
    rows = {r["metric"]: r for r in evaluation_service.get_benchmark_comparison()["metrics"]}
    for name in NOT_MEASURED_METRICS:
        assert rows[name]["status"] == "NOT MEASURED"


def test_summary_counts_come_from_the_scenario_run():
    out = evaluation_service.get_benchmark_comparison()
    assert out["scenarios_total"] == 10
    assert out["scenarios_passed"] == sum(1 for r in out["metrics"] if r["status"] == "PASS")


def test_endpoint_serves_the_same_contract():
    body = client.get("/api/evaluation/benchmarks").json()
    assert {"metrics", "feature_matrix", "overall_assessment"} <= set(body)
