from __future__ import annotations

from types import SimpleNamespace
from typing import Any

import pytest
from fastapi.testclient import TestClient

from intake.app import create_app
from intake.config import Settings
from intake.models import EnquiryIn, LLMTriage

API_KEY = "test-key-123"


def make_settings(**overrides: Any) -> Settings:
    values: dict[str, Any] = {"INTAKE_API_KEY": API_KEY, "OPENAI_API_KEY": None, "BOOKING_LINK": None}
    values.update(overrides)
    return Settings(_env_file=None, **values)


class FakeResponses:
    """Stands in for client.responses: returns a canned LLMTriage or raises."""

    def __init__(self, result: LLMTriage | Exception | None) -> None:
        self.result = result
        self.calls: list[dict[str, Any]] = []

    def parse(self, **kwargs: Any) -> SimpleNamespace:
        self.calls.append(kwargs)
        if isinstance(self.result, Exception):
            raise self.result
        return SimpleNamespace(output_parsed=self.result)


class FakeClient:
    def __init__(self, result: LLMTriage | Exception | None) -> None:
        self.responses = FakeResponses(result)


def llm_result(**overrides: Any) -> LLMTriage:
    values: dict[str, Any] = {
        "category": "AI automation",
        "urgency": "Medium",
        "lead_score": 78,
        "summary": "A dental practice wants to automate copying booking emails into a spreadsheet.",
        "budget": "£2,000 to £5,000",
        "timeline": "By the end of January",
        "suggested_next_step": "Book a discovery call.",
        "reply_subject": "Automating your booking emails",
        "reply_body": (
            "Hi Sarah,\n\nThanks for getting in touch.\n\nCould we have a short call?\n\nKind regards,\nPraise"
        ),
        "confidence": "high",
        "risk_flags": [],
    }
    values.update(overrides)
    return LLMTriage(**values)


@pytest.fixture
def enquiry_payload() -> dict[str, Any]:
    return {
        "enquiry_id": "17",
        "name": "Sarah Jones",
        "email": "Sarah.Jones@example.com",
        "company": "Jones Dental",
        "phone": "",
        "service_interest": "AI automation",
        "budget": "£2,000 to £5,000",
        "message": "We spend hours copying booking emails into a spreadsheet. Could you automate this with AI?",
        "source": "Power Apps form",
    }


@pytest.fixture
def enquiry(enquiry_payload: dict[str, Any]) -> EnquiryIn:
    return EnquiryIn(**enquiry_payload)


@pytest.fixture
def client() -> TestClient:
    return TestClient(create_app(make_settings()))
