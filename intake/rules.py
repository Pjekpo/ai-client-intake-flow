"""Rule-based triage. Used when no OpenAI key is set, or when the OpenAI call fails, so the flow never breaks."""

from __future__ import annotations

import re

from .models import EnquiryIn, LLMTriage

_SPAM = re.compile(
    r"\b(seo|backlinks?|guest posts?|crypto|bitcoin|forex|casino|first page of google|rank your (site|website)|"
    r"web traffic|lead lists?|buy (an? )?email list|loan offer|whatsapp me)\b",
    re.I,
)
_URL = re.compile(r"https?://|www\.", re.I)
_SUPPORT = re.compile(
    r"\b(stopped working|not working|isn'?t working|broken|is down|keeps failing|error message|bug)\b", re.I
)
_WORKSHOP = re.compile(r"\b(workshops?|training|teach|courses?|upskill\w*|session for (my|our) (team|staff))\b", re.I)
_CHATBOT = re.compile(
    r"\b(chat ?bots?|ai agents?|virtual assistants?|voice agents?|receptionist|answer (customer |client )?questions|"
    r"whatsapp bot|assistant (on|for) (my|our) (site|website))\b",
    re.I,
)
_AUTOMATION = re.compile(
    r"\b(automat\w*|workflows?|zapier|make\.com|power automate|integrat\w*|manual (data )?entry|spreadsheets?|"
    r"invoices?|repetitive|admin|copy(ing)? and past\w*|emails? (sorting|triage))\b",
    re.I,
)
_PARTNER = re.compile(
    r"\b(partnership|partner with|collaborat\w*|white ?label|resell\w*|outsourc\w*|our agency|we offer|"
    r"supplier)\b",
    re.I,
)
_OUT_OF_SCOPE = re.compile(
    r"\b(websites?|web site|wordpress|shopify|wix|crm|logo|it support|laptop|printer|social media posts?)\b", re.I
)
_AI = re.compile(r"\b(ai|a\.i\.|artificial intelligence|gpt|chatgpt|llm|machine learning)\b", re.I)

_HIGH = re.compile(
    r"\b(urgent\w*|asap|as soon as possible|today|tomorrow|this week|immediately|end of (the )?week|"
    r"within (a|one|1|2|two) weeks?)\b",
    re.I,
)
_LOW = re.compile(r"\b(no rush|just exploring|just curious|next year|in a few months|sometime|no hurry)\b", re.I)
_MONEY = re.compile(r"£\s?\d[\d,]*(\.\d+)?\s?(k|K)?")
_TIMELINE = re.compile(
    r"\b(asap|urgent\w*|by (the )?(end of )?(january|february|march|april|may|june|july|august|september|october|"
    r"november|december|next week|next month|friday|monday)|within \d+ (days|weeks|months)|next (week|month)|"
    r"this (week|month))\b",
    re.I,
)

_BUDGET_POINTS = {
    "under £500": -5,
    "£500 to £2,000": 5,
    "£2,000 to £5,000": 15,
    "over £5,000": 20,
}

_FORM_CATEGORY = {
    "ai automation": "AI automation",
    "ai chatbot or agent": "AI chatbot or agent",
    "ai workshop or training": "AI workshop or training",
}


def _first_name(name: str) -> str:
    return name.split()[0].strip(",") if name.split() else name


def classify(enquiry: EnquiryIn) -> tuple[str, str]:
    """Return (category, confidence)."""
    text = enquiry.message
    if _SPAM.search(text) or len(_URL.findall(text)) >= 3:
        return "Spam", "high"
    if _SUPPORT.search(text) and re.search(r"\b(our|my|the) (bot|chatbot|automation|flow|agent)\b", text, re.I):
        return "Existing client support", "medium"

    scores = {
        "AI workshop or training": len(_WORKSHOP.findall(text)),
        "AI chatbot or agent": len(_CHATBOT.findall(text)),
        "AI automation": len(_AUTOMATION.findall(text)),
    }
    form_hint = _FORM_CATEGORY.get((enquiry.service_interest or "").lower())
    if form_hint:
        scores[form_hint] += 1
    best, best_score = max(scores.items(), key=lambda item: item[1])
    if best_score >= 2:
        return best, "high"
    if best_score == 1:
        return best, "medium"
    if _PARTNER.search(text):
        return "Partnership or supplier", "medium"
    if _OUT_OF_SCOPE.search(text) and not _AI.search(text):
        return "Out of scope", "medium"
    if _AI.search(text):
        return "AI automation", "low"
    return "AI automation", "low"


def urgency(enquiry: EnquiryIn, category: str) -> str:
    if category == "Spam":
        return "Low"
    if category == "Existing client support" or _HIGH.search(enquiry.message):
        return "High"
    if _LOW.search(enquiry.message):
        return "Low"
    return "Medium"


def lead_score(enquiry: EnquiryIn, category: str, timeline: str) -> int:
    if category == "Spam":
        return 0
    score = 50
    if enquiry.company:
        score += 15
    score += _BUDGET_POINTS.get((enquiry.budget or "").lower(), 0)
    if len(enquiry.message) >= 200:
        score += 10
    if timeline != "Not stated":
        score += 5
    if category == "Out of scope":
        score = min(score, 20)
    elif category == "Partnership or supplier":
        score = min(score, 30)
    return max(0, min(100, score))


def stated_budget(enquiry: EnquiryIn) -> str:
    match = _MONEY.search(enquiry.message)
    if match:
        return match.group(0).replace(" ", "")
    if enquiry.budget and enquiry.budget.lower() != "not sure":
        return enquiry.budget
    return "Not stated"


def stated_timeline(enquiry: EnquiryIn) -> str:
    match = _TIMELINE.search(enquiry.message)
    return match.group(0) if match else "Not stated"


def _call_line(booking_link: str | None) -> str:
    if booking_link:
        return f"You can pick a time that suits you here: {booking_link}"
    return "Let me know a couple of times that suit you this week or next."


def draft_reply(enquiry: EnquiryIn, category: str, business: str, booking_link: str | None) -> tuple[str, str]:
    first = _first_name(enquiry.name)
    at_company = f" at {enquiry.company}" if enquiry.company else ""
    call = _call_line(booking_link)
    if category == "Spam":
        return "", ""
    if category == "Out of scope":
        body = (
            f"Hi {first},\n\nThank you for getting in touch with {business}. We focus on AI automation, AI chatbots "
            f"and agents, and AI training, so what you have described is not something we offer.\n\n"
            f"If there is a repetitive task{at_company} that you would like AI to take off your plate, I would be "
            f"happy to talk it through."
        )
        return f"Your enquiry to {business}", body
    if category == "Existing client support":
        body = (
            f"Hi {first},\n\nThanks for letting me know, and sorry for the disruption. I am looking into it now.\n\n"
            "To help me find the cause quickly, could you tell me when you first noticed the problem and send a "
            "screenshot of any error you saw?\n\nI will update you as soon as I know more."
        )
        return "We are looking into your issue", body
    if category == "Partnership or supplier":
        body = (
            f"Hi {first},\n\nThank you for reaching out to {business}. I have your message and will review it.\n\n"
            "If it is a good fit for what we do, I will come back to you to arrange a conversation."
        )
        return f"Thanks for contacting {business}", body
    topic = {
        "AI automation": "automating part of your work",
        "AI chatbot or agent": "an AI chatbot or agent",
        "AI workshop or training": "AI training for you and your team",
    }[category]
    questions = {
        "AI automation": "Which tools do you use for this today, and roughly how many hours a week does it take?",
        "AI chatbot or agent": "Where would the assistant live (your website, WhatsApp or internal use), and what "
        "are the questions it would answer most often?",
        "AI workshop or training": "How many people would attend, and what do you most want them to be able to do "
        "afterwards?",
    }[category]
    body = (
        f"Hi {first},\n\nThanks for getting in touch about {topic}{at_company}. {questions}\n\n"
        f"The best next step is a short call so I can understand what you need and where AI would help most. {call}"
    )
    return f"Your enquiry to {business}", body


def triage(enquiry: EnquiryIn, business: str, booking_link: str | None) -> LLMTriage:
    category, confidence = classify(enquiry)
    timeline = stated_timeline(enquiry)
    subject, body = draft_reply(enquiry, category, business, booking_link)
    company = f" from {enquiry.company}" if enquiry.company else ""
    excerpt = enquiry.message[:140] + ("..." if len(enquiry.message) > 140 else "")
    summary = f'{enquiry.name}{company} ({category}): "{excerpt}"'
    next_step = {
        "Spam": "No action needed.",
        "Out of scope": "Send the polite decline.",
        "Existing client support": "Check the client's automation logs and reply today.",
        "Partnership or supplier": "Decide whether the partnership is worth a call.",
    }.get(category, "Approve the draft and book a discovery call.")
    return LLMTriage(
        category=category,  # type: ignore[arg-type]
        urgency=urgency(enquiry, category),  # type: ignore[arg-type]
        lead_score=lead_score(enquiry, category, timeline),
        summary=summary,
        budget=stated_budget(enquiry),
        timeline=timeline,
        suggested_next_step=next_step,
        reply_subject=subject,
        reply_body=body,
        confidence=confidence,  # type: ignore[arg-type]
        risk_flags=[],
    )
