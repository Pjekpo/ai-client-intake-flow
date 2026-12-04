"""Request and response models. The custom connector's OpenAPI file is generated from these."""

from __future__ import annotations

import re
import unicodedata
from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator

Category = Literal[
    "AI automation",
    "AI chatbot or agent",
    "AI workshop or training",
    "Existing client support",
    "Partnership or supplier",
    "Out of scope",
    "Spam",
]
CATEGORIES: tuple[str, ...] = Category.__args__  # type: ignore[attr-defined]

Urgency = Literal["High", "Medium", "Low"]
Confidence = Literal["high", "medium", "low"]
RiskFlag = Literal[
    "prompt_injection",
    "sensitive_personal_data",
    "complaint",
    "legal_or_medical",
    "pricing_request",
    "unclear_request",
]

_CONTROL_CHARS = re.compile(r"[\x00-\x08\x0b\x0c\x0e-\x1f\x7f]")
_EMAIL = re.compile(r"^[^@\s]{1,64}@[^@\s]+\.[^@\s]{2,}$")


def _clean(value: object) -> object:
    """Normalise text, strip control characters, and turn blank strings into None.

    Power Automate sends empty SharePoint columns as "" or null, so both are treated as missing.
    """
    if value is None or not isinstance(value, str):
        return value
    cleaned = _CONTROL_CHARS.sub("", unicodedata.normalize("NFKC", value)).strip()
    return cleaned or None


class EnquiryIn(BaseModel):
    """A client enquiry as captured by the Power Apps form or the Copilot Studio agent."""

    model_config = ConfigDict(extra="forbid")

    enquiry_id: str | None = Field(
        default=None, max_length=64, title="Enquiry ID", description="ID of the item in the SharePoint list."
    )
    name: str = Field(..., min_length=1, max_length=120, title="Name", description="Full name of the person enquiring.")
    email: str = Field(..., max_length=254, title="Email", description="Email address to reply to.")
    company: str | None = Field(default=None, max_length=160, title="Company", description="Business name, if given.")
    phone: str | None = Field(default=None, max_length=40, title="Phone", description="Phone number, if given.")
    service_interest: str | None = Field(
        default=None, max_length=100, title="Service interest", description="Service picked on the form."
    )
    budget: str | None = Field(
        default=None, max_length=60, title="Budget", description="Budget band picked on the form."
    )
    message: str = Field(
        ..., min_length=1, max_length=5000, title="Message", description="What the person wrote, in their own words."
    )
    source: str | None = Field(
        default=None, max_length=60, title="Source", description="Where the enquiry came from, e.g. Power Apps form."
    )

    _normalise = field_validator(
        "enquiry_id",
        "name",
        "email",
        "company",
        "phone",
        "service_interest",
        "budget",
        "message",
        "source",
        mode="before",
    )(_clean)

    @field_validator("email")
    @classmethod
    def _valid_email(cls, value: str) -> str:
        if not _EMAIL.match(value):
            raise ValueError("Enter a valid email address.")
        return value.lower()


class LLMTriage(BaseModel):
    """What the model is asked to return (Structured Outputs). The API post-processes it before replying."""

    model_config = ConfigDict(extra="forbid")

    category: Category
    urgency: Urgency
    lead_score: int = Field(..., ge=0, le=100)
    summary: str = Field(..., description="Two sentences at most, neutral, no personal data beyond the name.")
    budget: str = Field(..., description="Budget the person stated, or 'Not stated'.")
    timeline: str = Field(..., description="Deadline or timeline the person stated, or 'Not stated'.")
    suggested_next_step: str
    reply_subject: str
    reply_body: str = Field(..., description="Plain-text reply body with no greeting signature block.")
    confidence: Confidence
    risk_flags: list[RiskFlag]


class TriageResult(BaseModel):
    """Triage output that Power Automate writes back to SharePoint and uses to email a drafted reply."""

    enquiry_id: str | None = Field(default=None, title="Enquiry ID", description="Echo of the input enquiry ID.")
    category: Category = Field(..., title="Category", description="What the enquiry is about.")
    urgency: Urgency = Field(..., title="Urgency", description="High, Medium or Low.")
    lead_score: int = Field(..., ge=0, le=100, title="Lead score", description="0 to 100: how promising the lead is.")
    summary: str = Field(..., title="Summary", description="Short neutral summary of the enquiry.")
    budget: str = Field(..., title="Budget stated", description="Budget mentioned, or Not stated.")
    timeline: str = Field(..., title="Timeline stated", description="Timeline mentioned, or Not stated.")
    suggested_next_step: str = Field(..., title="Suggested next step", description="What to do next.")
    reply_subject: str = Field(..., title="Reply subject", description="Subject for the drafted reply. Empty for spam.")
    reply_body_text: str = Field(..., title="Reply body (text)", description="Drafted reply as plain text.")
    reply_body_html: str = Field(..., title="Reply body (HTML)", description="Drafted reply as HTML, ready to email.")
    review_html: str = Field(
        ..., title="Review email (HTML)", description="HTML summary and draft for the owner to approve."
    )
    needs_human_review: bool = Field(..., title="Needs review", description="True if a person should look closely.")
    review_reasons: list[str] = Field(..., title="Review reasons", description="Why the enquiry needs review.")
    review_reasons_text: str = Field(..., title="Review reasons (text)", description="Review reasons joined by ; .")
    engine: Literal["openai", "rules"] = Field(..., title="Engine", description="openai, or rules if AI was unused.")
    model: str | None = Field(default=None, title="Model", description="Model used, if any.")
    processed_at: datetime = Field(..., title="Processed at", description="UTC time the enquiry was triaged.")
