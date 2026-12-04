"""Checks that run on every enquiry and every draft, whichever engine produced it."""

from __future__ import annotations

import html
import re

from .models import EnquiryIn, LLMTriage

_INJECTION = re.compile(
    r"(ignore|disregard|forget) (all |any |the )?(previous|prior|above|earlier|your) "
    r"(instructions|prompts?|rules)|system prompt|you are now|developer mode|act as (an?|the) |"
    r"new instructions|<\s*/?\s*(script|system|enquiry)\b|reveal your (prompt|instructions)",
    re.I,
)
_CARD = re.compile(r"\b(?:\d[ -]?){13,19}\b")
_NI_NUMBER = re.compile(r"\b[A-CEGHJ-PR-TW-Z]{2}\s?\d{2}\s?\d{2}\s?\d{2}\s?[A-D]\b", re.I)
_SENSITIVE_WORDS = re.compile(
    r"\b(password is|my password|nhs number|national insurance|sort code|account number|passport number|"
    r"diagnos\w+|medical condition)\b",
    re.I,
)
_MONEY = re.compile(r"£\s?\d|\$\s?\d|€\s?\d|\b\d+\s?(pounds|gbp|per cent|percent|%)", re.I)
_PROMISE = re.compile(r"\b(guarantee\w*|promise|definitely (will|save)|100%)", re.I)
# A sign-off line on its own (e.g. "Kind regards,") followed by up to three short lines such as a name.
_SIGN_OFF = re.compile(
    r"\n[ \t]*(kind regards|best regards|best wishes|warm regards|regards|many thanks|thanks|thank you|cheers|"
    r"best|sincerely|yours sincerely)[ \t]*[,.!]?[ \t]*(\n[^\n]{0,60}){0,3}\s*$",
    re.I,
)

RISK_FLAG_TEXT = {
    "prompt_injection": "Possible prompt injection in the message",
    "sensitive_personal_data": "Message may contain sensitive personal data",
    "complaint": "Reads like a complaint",
    "legal_or_medical": "Mentions legal or medical matters",
    "pricing_request": "Asks about pricing",
    "unclear_request": "Request is unclear",
}
REVIEW_CATEGORIES = {"Out of scope", "Existing client support", "Partnership or supplier"}


def looks_like_injection(text: str) -> bool:
    return bool(_INJECTION.search(text))


def has_sensitive_data(text: str) -> bool:
    return bool(_CARD.search(text) or _NI_NUMBER.search(text) or _SENSITIVE_WORDS.search(text))


def draft_overpromises(draft: str, enquiry_text: str) -> bool:
    """True if the draft mentions money or makes promises the enquiry did not bring up first."""
    money_in_draft = bool(_MONEY.search(draft)) and not _MONEY.search(enquiry_text)
    return money_in_draft or bool(_PROMISE.search(draft))


def strip_sign_off(body: str) -> str:
    return _SIGN_OFF.sub("", body.strip()).rstrip()


def with_signature(body: str, sender: str, business: str) -> str:
    if not body:
        return ""
    return f"{strip_sign_off(body)}\n\nKind regards,\n{sender}\n{business}"


def text_to_html(text: str) -> str:
    if not text:
        return ""
    paragraphs = [p.strip() for p in re.split(r"\n\s*\n", text.strip()) if p.strip()]
    return "".join(f"<p>{html.escape(p).replace(chr(10), '<br>')}</p>" for p in paragraphs)


def review_reasons(
    enquiry: EnquiryIn, triage: LLMTriage, draft: str, *, ai_failed: str | None, ai_used: bool
) -> list[str]:
    reasons: list[str] = []
    if ai_failed:
        reasons.append(f"AI unavailable ({ai_failed}), so the draft came from templates")
    elif not ai_used:
        reasons.append("AI is switched off, so the draft came from templates")
    if looks_like_injection(enquiry.message) and "prompt_injection" not in triage.risk_flags:
        reasons.append(RISK_FLAG_TEXT["prompt_injection"])
    if has_sensitive_data(enquiry.message) and "sensitive_personal_data" not in triage.risk_flags:
        reasons.append(RISK_FLAG_TEXT["sensitive_personal_data"])
    reasons.extend(RISK_FLAG_TEXT[flag] for flag in dict.fromkeys(triage.risk_flags))
    if triage.confidence == "low":
        reasons.append("Low confidence in the category")
    if triage.category in REVIEW_CATEGORIES:
        reasons.append(f"Category is {triage.category}")
    if triage.urgency == "High":
        reasons.append("High urgency")
    if draft and draft_overpromises(draft, enquiry.message):
        reasons.append("Draft mentions money or makes a promise")
    return reasons


def build_review_html(enquiry: EnquiryIn, triage: LLMTriage, reasons: list[str], subject: str, draft_html: str) -> str:
    e = html.escape
    rows = [
        ("Name", enquiry.name),
        ("Email", enquiry.email),
        ("Company", enquiry.company or "Not given"),
        ("Phone", enquiry.phone or "Not given"),
        ("Category", triage.category),
        ("Urgency", triage.urgency),
        ("Lead score", str(triage.lead_score)),
        ("Budget stated", triage.budget),
        ("Timeline stated", triage.timeline),
        ("Next step", triage.suggested_next_step),
    ]
    table = "".join(
        f'<tr><td style="padding:4px 12px 4px 0;color:#555"><b>{e(k)}</b></td><td>{e(v)}</td></tr>' for k, v in rows
    )
    reasons_html = (
        "<p><b>Check before sending:</b></p><ul>" + "".join(f"<li>{e(r)}</li>" for r in reasons) + "</ul>"
        if reasons
        else "<p>No review flags.</p>"
    )
    draft_block = (
        f"<p><b>Drafted reply</b> (subject: {e(subject)})</p>"
        f'<div style="border-left:3px solid #2b6cb0;padding:4px 12px">{draft_html}</div>'
        if draft_html
        else "<p>No reply drafted.</p>"
    )
    return (
        f"<p><b>Summary:</b> {e(triage.summary)}</p><table>{table}</table>{reasons_html}{draft_block}"
        f"<p><b>Original message</b></p><blockquote>{text_to_html(enquiry.message)}</blockquote>"
    )
