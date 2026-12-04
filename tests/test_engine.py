from __future__ import annotations

import pytest

from intake.engine import triage_enquiry
from intake.models import EnquiryIn

from .conftest import FakeClient, llm_result, make_settings


def _enquiry(message: str, **extra) -> EnquiryIn:
    return EnquiryIn(name="Sam Patel", email="sam@example.com", message=message, **extra)


@pytest.mark.parametrize(
    ("message", "category"),
    [
        ("Can you automate our invoice admin? We copy data between Xero and a spreadsheet.", "AI automation"),
        ("We want a chatbot on our website to answer customer questions out of hours.", "AI chatbot or agent"),
        ("Could you run an AI workshop for my team of 12 next month?", "AI workshop or training"),
        ("Our chatbot has stopped working since this morning.", "Existing client support"),
        ("I can get your site to the first page of Google with backlinks. Reply now.", "Spam"),
        ("I need a new WordPress website for my bakery.", "Out of scope"),
        ("We are an agency and would like to discuss a white label partnership.", "Partnership or supplier"),
    ],
)
def test_rules_categories(message: str, category: str) -> None:
    result = triage_enquiry(_enquiry(message), make_settings())
    assert result.category == category
    assert result.engine == "rules"


def test_spam_gets_no_reply_and_no_review() -> None:
    result = triage_enquiry(_enquiry("Cheap SEO and backlinks for your business!"), make_settings())
    assert result.reply_subject == "" and result.reply_body_text == "" and result.reply_body_html == ""
    assert result.needs_human_review is False
    assert result.lead_score == 0


def test_urgency_and_support_are_high() -> None:
    result = triage_enquiry(
        _enquiry("Our automation is broken and invoices are not going out. Urgent!"), make_settings()
    )
    assert result.urgency == "High"
    assert "High urgency" in result.review_reasons


def test_low_urgency_when_exploring() -> None:
    result = triage_enquiry(_enquiry("No rush, just exploring whether AI could automate our admin."), make_settings())
    assert result.urgency == "Low"


def test_lead_score_rewards_budget_and_company() -> None:
    weak = triage_enquiry(_enquiry("Automate stuff?"), make_settings())
    strong = triage_enquiry(
        _enquiry("Automate our invoice workflow " * 10, company="Acme Ltd", budget="Over £5,000"), make_settings()
    )
    assert strong.lead_score > weak.lead_score


def test_booking_link_used_in_rules_draft() -> None:
    settings = make_settings(BOOKING_LINK="https://cal.example.com/praise")
    result = triage_enquiry(_enquiry("Please automate our admin emails."), settings)
    assert "https://cal.example.com/praise" in result.reply_body_text


def test_openai_failure_falls_back_to_rules() -> None:
    client = FakeClient(TimeoutError("slow"))
    result = triage_enquiry(_enquiry("Please automate our admin emails."), make_settings(), client)
    assert result.engine == "rules"
    assert result.needs_human_review is True
    assert result.review_reasons[0].startswith("AI unavailable (TimeoutError)")


def test_openai_result_gets_single_signature() -> None:
    client = FakeClient(llm_result())
    result = triage_enquiry(_enquiry("Automate our booking emails please."), make_settings(), client)
    assert result.reply_body_text.count("Kind regards,") == 1
    assert result.reply_body_text.endswith("Kind regards,\nPraise Ekpo\nUpward Forge")
    assert result.reply_subject == "Automating your booking emails"


def test_openai_booking_link_appended() -> None:
    client = FakeClient(llm_result())
    settings = make_settings(BOOKING_LINK="https://cal.example.com/praise")
    result = triage_enquiry(_enquiry("Automate our booking emails please."), settings, client)
    assert "https://cal.example.com/praise\n\nKind regards," in result.reply_body_text


def test_openai_spam_has_no_draft() -> None:
    client = FakeClient(llm_result(category="Spam", reply_subject="x", reply_body="y"))
    result = triage_enquiry(_enquiry("Buy followers"), make_settings(), client)
    assert result.reply_body_text == "" and result.needs_human_review is False


def test_reasoning_effort_can_be_turned_off() -> None:
    client = FakeClient(llm_result())
    triage_enquiry(_enquiry("Automate please"), make_settings(OPENAI_REASONING_EFFORT=""), client)
    assert "reasoning" not in client.responses.calls[0]
    client = FakeClient(llm_result())
    triage_enquiry(_enquiry("Automate please"), make_settings(), client)
    assert client.responses.calls[0]["reasoning"] == {"effort": "low"}
