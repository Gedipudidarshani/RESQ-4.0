"""
LLM extraction pipeline: propose (LLM) -> validate (deterministic) -> apply (provenance) -> fail closed.

Safety properties (each covered by a test):
  * The model can only fill the fields in `LLMExtraction`; it cannot create actions, change incident state,
    set urgency, or supply coordinates.
  * Only fields that pass the grounding validator are written, as AI_EXTRACTION provenance tied to the quote.
  * Any model error, timeout or invalid output falls back to the rule-based agent AND flags the incident for a human.
  * Transcripts are redacted (phone/e-mail) before being sent to the model.
"""
import logging
from dataclasses import dataclass
from typing import Dict, Optional

from backend.agents.voice_agent import voice_agent
from backend.core.clock import utc_now
from backend.core.orchestrator import orchestrator
from backend.core.persistence import db_engine
from backend.extraction.client import SYSTEM_PROMPT, LLMClient, build_user_message
from backend.extraction.pii import redact_pii
from backend.extraction.validator import ExtractionValidator, ValidationResult
from backend.models.enums import IncidentCategory, IncidentState, ProvenanceSource, UrgencyLevel, VerificationStatus
from backend.models.incident import FieldProvenance, IncidentRecord, LocationRecord, TimelineEvent

logger = logging.getLogger("resq.extraction")


@dataclass
class Outcome:
    validation: Optional[ValidationResult]
    error: Optional[str] = None

    @property
    def ok(self) -> bool:
        return self.error is None and self.validation is not None and self.validation.status == "ok"


class ExtractionPipeline:
    def __init__(self, client: LLMClient, validator: Optional[ExtractionValidator] = None):
        self.client = client
        self.validator = validator or ExtractionValidator()

    def run(self, text: str, language: str) -> Outcome:
        """Call the model on the REDACTED transcript and validate against that same redacted text."""
        safe = redact_pii(text)
        try:
            raw = self.client.complete(SYSTEM_PROMPT, build_user_message(safe, language))
        except Exception as exc:  # network, auth, timeout, rate limit: all fail closed
            logger.warning("llm_call_failed type=%s", type(exc).__name__)
            return Outcome(None, error=f"{type(exc).__name__}")
        return Outcome(self.validator.validate(raw, safe))

    def extract_only(self, text: str, language: str) -> Dict[str, object]:
        """For evaluation: validated labels, or {} when the model failed (which then counts as wrong)."""
        out = self.run(text, language)
        return dict(out.validation.labels) if out.ok else {}

    # ------------------------------------------------------------------ apply to an incident
    def process(self, incident: IncidentRecord, text: str, language: str) -> IncidentRecord:
        outcome = self.run(text, language)
        if not outcome.ok:
            reason = outcome.error or (outcome.validation.detail if outcome.validation else "no output")
            incident = voice_agent.process_utterance(incident, text, language)   # rule-based fallback
            return orchestrator.handle_ai_service_failure(incident.incident_id, "LLM Extraction Pipeline", reason)

        v = outcome.validation
        now = utc_now().isoformat()
        incident.raw_transcript = (incident.raw_transcript + " " + text).strip()   # raw text stays local
        incident.language = language
        incident.category = IncidentCategory(v.labels["category"])

        def field(name: str, value, quote: Optional[str]) -> FieldProvenance:
            return FieldProvenance(
                field_name=name, current_value=value, original_value=value,
                source=ProvenanceSource.AI_EXTRACTION, timestamp=now,
                confidence=0.5,  # neutral placeholder: the model gives no calibrated confidence, and none is invented
                verification_status=VerificationStatus.CALLER_REPORTED,
                extraction_method="LLM extraction, quote-grounded (validator-checked)", transcript_reference=quote)

        if v.labels["casualty_reported"]:
            incident.fields["reported_injuries"] = field("reported_injuries", "Casualty reported by caller",
                                                         v.evidence.get("casualty_reported"))
            incident.urgency = UrgencyLevel.CRITICAL
        if v.labels["affected_count"] is not None:
            incident.fields["affected_count"] = field("affected_count", v.labels["affected_count"],
                                                      v.evidence.get("affected_count"))
        if v.incident_location_text:
            # A landmark as spoken. NEVER geocoded here: no coordinates, always UNCERTAIN.
            incident.locations.incident_location = LocationRecord(
                description=v.incident_location_text, source=ProvenanceSource.AI_EXTRACTION, timestamp=now,
                precision="Landmark / Approximate (Requires exact pin)",
                verification_status=VerificationStatus.UNCERTAIN, confidence=0.5)
        if v.labels["caller_is_remote"]:
            incident.locations.is_separated = True
            incident.locations.separation_rationale = f"Caller said: \"{v.evidence.get('caller_is_remote', '')}\""
            incident.locations.caller_location = LocationRecord(
                description="Caller not at the scene (per caller)", source=ProvenanceSource.AI_EXTRACTION,
                timestamp=now, precision="Unknown", verification_status=VerificationStatus.CALLER_REPORTED,
                confidence=0.5)

        voice_agent._generate_adaptive_follow_up(incident, language)
        db_engine.save_incident(incident)
        db_engine.log_event(TimelineEvent(
            incident_id=incident.incident_id, event_type="AGENT_INFERENCE", actor="LLM Extraction Pipeline",
            summary=f"Extracted category '{incident.category.value}' with {len(v.evidence)} grounded field(s); "
                    f"{len(v.rejections)} rejected by the validator",
            details={"rejections": v.rejections, "flags": v.flags, "evidence_fields": sorted(v.evidence)}))
        if incident.state == IncidentState.RECEIVED:
            orchestrator.transition_state(incident.incident_id, IncidentState.INFORMATION_GATHERING,
                                          "LLM Extraction Pipeline", "intake processed")
        return db_engine.get_incident(incident.incident_id)


def default_pipeline() -> Optional[ExtractionPipeline]:
    """A real-model pipeline, or None when no API key / SDK is available (caller then uses the rule-based agent)."""
    try:
        from backend.extraction.client import AnthropicClient
        return ExtractionPipeline(AnthropicClient())
    except Exception as exc:
        logger.info("llm extraction unavailable (%s); using the rule-based agent", type(exc).__name__)
        return None
