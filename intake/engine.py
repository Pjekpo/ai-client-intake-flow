"""Triage an enquiry with OpenAI, falling back to rules, then apply the guardrails."""

from __future__ import annotations

import logging
import time
from datetime import UTC, datetime
from typing import Any

from . import guardrails, rules
from .config import Settings
from .models import EnquiryIn, LLMTriage, TriageResult
from .prompts import build_system_prompt, build_user_prompt

logger = logging.getLogger("intake")


def make_openai_client(settings: Settings) -> Any | None:
    if not settings.OPENAI_API_KEY:
        return None
    from openai import OpenAI

    return OpenAI(api_key=settings.OPENAI_API_KEY, timeout=settings.OPENAI_TIMEOUT_SECONDS, max_retries=1)


def _ask_openai(client: Any, settings: Settings, enquiry: EnquiryIn) -> LLMTriage:
    request: dict[str, Any] = {
        "model": settings.OPENAI_MODEL,
        "instructions": build_system_prompt(settings.BUSINESS_NAME, settings.SENDER_NAME),
        "input": [{"role": "user", "content": build_user_prompt(enquiry)}],
        "text_format": LLMTriage,
        "max_output_tokens": 1500,
        "store": False,
    }
    if settings.OPENAI_REASONING_EFFORT:
        request["reasoning"] = {"effort": settings.OPENAI_REASONING_EFFORT}
    response = client.responses.parse(**request)
    parsed = getattr(response, "output_parsed", None)
    if parsed is None:
        raise RuntimeError("model returned no structured output")
    return parsed


def triage_enquiry(enquiry: EnquiryIn, settings: Settings, client: Any | None = None) -> TriageResult:
    started = time.perf_counter()
    ai_failed: str | None = None
    ai_used = client is not None
    triage: LLMTriage | None = None

    if client is not None:
        try:
            triage = _ask_openai(client, settings, enquiry)
        except Exception as exc:  # any failure falls back to rules so the flow keeps running
            ai_failed = type(exc).__name__
            logger.warning("openai_failed enquiry_id=%s error=%s", enquiry.enquiry_id, ai_failed)

    engine = "openai" if triage is not None else "rules"
    if triage is None:
        triage = rules.triage(enquiry, settings.BUSINESS_NAME, settings.BOOKING_LINK)

    if triage.category == "Spam":
        subject, body = "", ""
    else:
        subject = triage.reply_subject.strip()[:120] or f"Your enquiry to {settings.BUSINESS_NAME}"
        body = guardrails.with_signature(triage.reply_body, settings.SENDER_NAME, settings.BUSINESS_NAME)
        if engine == "openai" and settings.BOOKING_LINK and settings.BOOKING_LINK not in body:
            body = body.replace(
                "\n\nKind regards,",
                f"\n\nYou can pick a time that suits you here: {settings.BOOKING_LINK}\n\nKind regards,",
                1,
            )

    reasons = guardrails.review_reasons(enquiry, triage, body, ai_failed=ai_failed, ai_used=ai_used)
    body_html = guardrails.text_to_html(body)
    result = TriageResult(
        enquiry_id=enquiry.enquiry_id,
        category=triage.category,
        urgency=triage.urgency,
        lead_score=triage.lead_score,
        summary=triage.summary.strip()[:400],
        budget=triage.budget.strip()[:80] or "Not stated",
        timeline=triage.timeline.strip()[:80] or "Not stated",
        suggested_next_step=triage.suggested_next_step.strip()[:200],
        reply_subject=subject,
        reply_body_text=body,
        reply_body_html=body_html,
        review_html=guardrails.build_review_html(enquiry, triage, reasons, subject, body_html),
        needs_human_review=bool(reasons) and triage.category != "Spam",
        review_reasons=reasons,
        review_reasons_text="; ".join(reasons),
        engine=engine,
        model=settings.OPENAI_MODEL if engine == "openai" else None,
        processed_at=datetime.now(UTC).replace(microsecond=0),
    )
    # No names, emails or message text in logs.
    logger.info(
        "triaged enquiry_id=%s category=%s urgency=%s score=%s engine=%s review=%s ms=%d",
        enquiry.enquiry_id,
        result.category,
        result.urgency,
        result.lead_score,
        engine,
        result.needs_human_review,
        (time.perf_counter() - started) * 1000,
    )
    return result
