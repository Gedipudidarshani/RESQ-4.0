"""
RESQ 4.0 Evaluation Service

Everything returned here is MEASURED at request time by running the 10 required scenarios
end to end, or explicitly labelled NOT MEASURED. An earlier version returned hard-coded strings
(e.g. "96.8%", "0.32 sec", and scores for two baselines that were never implemented); those were
removed because nothing in the repository produced them.

Honest scope:
  * Each row is ONE scripted scenario (n = 1), not a rate over a call corpus.
  * No baseline system exists in this repository, so baseline columns say "not run".
  * There is no labelled call set, so classification accuracy / F1 / latency are NOT MEASURED.
"""
from typing import Dict, Any, List

from backend.data.test_scenarios import run_all_scenarios

NOT_RUN = "not run (no baseline implemented)"

# (metric label, scenario id that exercises it)
SCENARIO_BACKED_METRICS = [
    ("Normal emergency intake (category + injuries extracted)", "SCENARIO_1"),
    ("Caller/incident location separation", "SCENARIO_2"),
    ("Ambiguous landmark kept UNCERTAIN (never auto-geocoded)", "SCENARIO_3"),
    ("Contradictory statements flagged", "SCENARIO_4"),
    ("Disconnection handled as an incident event", "SCENARIO_5"),
    ("Concurrent incidents stay isolated", "SCENARIO_6"),
    ("Duplicate dispatch blocked by idempotency key", "SCENARIO_7"),
    ("AI-agent failure absorbed without data loss", "SCENARIO_8"),
    ("Backend restart state recovery", "SCENARIO_9"),
    ("Operator correction with provenance history", "SCENARIO_10"),
]

NOT_MEASURED_METRICS = [
    "Emergency intent classification accuracy",
    "Critical-field extraction F1",
    "End-to-end latency (p50 / p95)",
    "Tamil / English completion rate over a call corpus",
]


class EvaluationService:
    def get_benchmark_comparison(self) -> Dict[str, Any]:
        run = run_all_scenarios()
        by_id = {r.get("scenario_id", r.get("id")): r for r in run["results"]}

        metrics: List[Dict[str, Any]] = []
        for label, sid in SCENARIO_BACKED_METRICS:
            r = by_id.get(sid, {})
            metrics.append({
                "metric": label,
                "proposed_target": f"scenario passes ({sid}, n=1)",
                "baseline_a": NOT_RUN,
                "baseline_b": NOT_RUN,
                "resq_4": "PASS" if r.get("passed") else "FAIL",
                "status": "PASS" if r.get("passed") else "FAIL",
            })
        for label in NOT_MEASURED_METRICS:
            metrics.append({
                "metric": label,
                "proposed_target": "needs a labelled call set",
                "baseline_a": NOT_RUN,
                "baseline_b": NOT_RUN,
                "resq_4": "NOT MEASURED",
                "status": "NOT MEASURED",
            })

        feature_matrix = [
            {"feature": "Focus Paradigm", "baseline_a": "Completing a conversation", "baseline_b": "Conversational agent", "resq_4": "Continuously maintained incident"},
            {"feature": "Handling Communication Failure", "baseline_a": "Terminates call / lost context", "baseline_b": "Agent resets or hangs", "resq_4": "Treated as trackable incident event"},
            {"feature": "Confidence vs Verification", "baseline_a": "Unmodeled", "baseline_b": "Conflated with LLM confidence", "resq_4": "Separated: Confidence != Verification"},
            {"feature": "Dual Location Support", "baseline_a": "Single text field", "baseline_b": "Mixed up in prompt", "resq_4": "First-class Caller vs Incident records"},
            {"feature": "Action Lifecycle Tracking", "baseline_a": "Binary sent/not sent", "baseline_b": "Unverified API trigger", "resq_4": "Created -> Sent -> ACK"},
            {"feature": "Human-in-the-Loop Safeguards", "baseline_a": "Purely manual", "baseline_b": "Autonomous unverified actions", "resq_4": "Agents propose; Human operator authorizes"},
        ]

        return {
            "metrics": metrics,
            "feature_matrix": feature_matrix,
            "scenarios_passed": run["total_passed"],
            "scenarios_total": run["total_scenarios"],
            "feature_matrix_note": "Qualitative design comparison; the baseline columns describe typical designs, not systems that were run.",
            "overall_assessment": (
                f"{run['total_passed']}/{run['total_scenarios']} scripted scenarios pass. "
                f"{len(NOT_MEASURED_METRICS)} accuracy/latency metrics are NOT MEASURED: no labelled call set exists in this repository."
            ),
        }


evaluation_service = EvaluationService()
