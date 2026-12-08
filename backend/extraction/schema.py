"""
Strict schema for what an LLM is allowed to return.

Deliberately has NO field for actions, dispatch, coordinates or urgency: whatever the model says, it has no
channel through which to trigger anything. `extra="forbid"` means unknown keys (an attempted injection such as
"dispatch" or "latitude") make the whole output invalid rather than being silently ignored.
"""
from typing import Dict, Literal, Optional

from pydantic import BaseModel, ConfigDict, Field

CATEGORIES = (
    "Road Accident", "Medical Emergency", "Fire Hazard", "Structural Collapse",
    "Industrial Hazard / Leak", "Criminal Incident", "Flood / Natural Disaster", "Other Emergency",
)
Category = Literal[
    "Road Accident", "Medical Emergency", "Fire Hazard", "Structural Collapse",
    "Industrial Hazard / Leak", "Criminal Incident", "Flood / Natural Disaster", "Other Emergency",
]
GROUNDED_FIELDS = ("category", "casualty_reported", "affected_count", "caller_is_remote", "incident_location_text")


class LLMExtraction(BaseModel):
    model_config = ConfigDict(extra="forbid")

    category: Category
    casualty_reported: bool
    affected_count: Optional[int] = Field(default=None, ge=0, le=500)
    caller_is_remote: bool
    incident_location_text: Optional[str] = Field(default=None, max_length=200)
    # field name -> VERBATIM quote from the transcript that supports it. The validator checks every quote.
    evidence: Dict[str, str] = Field(default_factory=dict)
