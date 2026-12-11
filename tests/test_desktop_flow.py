"""Runs the desktop flow's JavaScript against the legacy CRM page in a headless browser.

Power Automate for desktop only runs on Windows, but the page logic and the three scripts the flow injects
can be tested here, using the sample CSV and the same priority rules as the flow.
"""

from __future__ import annotations

import csv
import re
from pathlib import Path

import pytest

ROOT = Path(__file__).parents[1]
FLOW_DIR = ROOT / "power-platform" / "desktop-flow"
ROBIN = (FLOW_DIR / "EnquiriesToLegacyCRM.robin.txt").read_text(encoding="utf-8")
SCRIPTS = re.findall(r"Javascript: \$'''(.*?)''' Result=> (\w+)", ROBIN, re.S)
SCRIPT = {name: body for body, name in SCRIPTS}
PRIORITY = {"High": "P1", "Medium": "P2"}


def _robin_unescape(text: str) -> str:
    return text.replace("\\\\", "\\").replace('\\"', '"').replace("\\'", "'")


def test_flow_has_three_scripts_with_safe_characters() -> None:
    assert [name for _, name in SCRIPTS] == ["PageState", "FillResult", "SaveState", "SaveDetail"]
    for script, _ in SCRIPTS:
        # Quotes, backslashes and $ would need escaping inside Robin's $'''...''' strings.
        assert not re.search(r"[\"'\\$]", script), script
        assert "function ExecuteScript()" in script


def test_robin_uses_action_names_from_a_real_export() -> None:
    """Names confirmed against a flow exported from Power Automate for desktop (Dec 2026)."""
    assert "File.WriteText.WriteText" not in ROBIN
    assert ROBIN.count("File.WriteText File:") == 5
    assert ROBIN.count("Text.Replace.ReplaceText Text: CsvText") == 3
    assert "IsRegEx" not in ROBIN
    assert "SET CrmUrl TO $'''https://upward-forge-intake.onrender.com/demo/legacy-crm'''" in ROBIN
    assert "file:///" not in ROBIN, "Edge can't be driven on local file pages without extra settings"
    for line in ROBIN.splitlines():
        if "Text.Replace.ReplaceText" in line:
            assert "ReplaceWith: $" + "'" * 6 not in line, "Replace with can't be empty"


def test_robin_columns_match_sample_csv() -> None:
    with (FLOW_DIR / "triaged-enquiries.csv").open(encoding="utf-8") as handle:
        header = next(csv.reader(handle))
    assert header == ["EnquiryId", "Name", "Email", "Company", "Category", "Urgency", "Summary"]
    assert "0 EnquiryId, 1 Name, 2 Email, 3 Company, 4 Category, 5 Urgency, 6 Summary" in ROBIN


def _sanitise(value: str) -> str:
    """Same replacements as the flow's three Replace text actions."""
    return value.replace("`", "'").replace("$", "-").replace("\\", "/")


def _fill_script(row: dict[str, str], priority: str) -> str:
    script = _robin_unescape(SCRIPT["FillResult"])
    columns = ["EnquiryId", "Name", "Email", "Company", "Category", "Urgency", "Summary"]
    for index, column in enumerate(columns):
        script = script.replace(f"%Row[{index}]%", _sanitise(row[column]))
    return script.replace("%Priority%", priority)


def _run(page, script: str) -> str:
    return page.evaluate(f"(() => {{ {script}; return ExecuteScript(); }})()")


@pytest.fixture(scope="module")
def page():
    sync_api = pytest.importorskip("playwright.sync_api")
    with sync_api.sync_playwright() as p:
        try:
            browser = p.chromium.launch()
        except Exception as exc:  # browser not installed
            pytest.skip(f"Chromium not available: {exc}")
        page = browser.new_page()
        page.goto((FLOW_DIR / "legacy-crm" / "index.html").as_uri())
        yield page
        browser.close()


def test_flow_scripts_against_legacy_crm(page) -> None:
    with (FLOW_DIR / "triaged-enquiries.csv").open(encoding="utf-8") as handle:
        rows = list(csv.DictReader(handle))

    # The flow waits for the form before typing (the web host shows a loading page while it wakes up).
    assert _run(page, _robin_unescape(SCRIPT["PageState"])) == "READY"
    page.evaluate("document.body.innerHTML = ''")  # what the host's loading page looks like to the script
    assert _run(page, _robin_unescape(SCRIPT["PageState"])) == "WAIT"
    page.reload()

    outcomes: dict[str, tuple[str, str]] = {}
    for row in rows:
        if row["Category"] == "Spam":
            outcomes[row["EnquiryId"]] = ("Skipped", "Spam")
            continue
        priority = PRIORITY.get(row["Urgency"], "P3")
        assert _run(page, _fill_script(row, priority)) == "SUBMITTED"
        state = "PENDING"
        for _ in range(10):
            page.wait_for_timeout(1000)
            state = _run(page, _robin_unescape(SCRIPT["SaveState"]))
            if state != "PENDING":
                break
        detail = _run(page, _robin_unescape(SCRIPT["SaveDetail"]))
        outcomes[row["EnquiryId"]] = ("Entered" if state == "OK" else "Failed", detail)

    assert outcomes["104"] == ("Skipped", "Spam")
    assert outcomes["105"] == ("Failed", "A lead with this email already exists.")
    for entered in ("101", "102", "103", "106"):
        assert outcomes[entered][0] == "Entered", outcomes[entered]
        assert re.fullmatch(r"LC-\d{6}", outcomes[entered][1])

    saved = page.evaluate("window.__leads")
    assert [lead["priority"] for lead in saved] == ["P2", "P1", "P3", "P1"]
    assert saved[1]["notes"].startswith("Needs a website chatbot")

    # Nothing persists: a reload starts from an empty list, so every flow run is repeatable.
    page.reload()
    assert page.evaluate("window.__leads.length") == 0


def test_script_injection_is_neutralised(page) -> None:
    hostile = {
        "EnquiryId": "999",
        "Name": "Eve`); document.title=`pwned",
        "Email": "eve${1}@example.com",
        "Company": "Back\\slash Ltd",
        "Category": "AI automation",
        "Urgency": "Low",
        "Summary": "test",
    }
    result = _run(page, _fill_script(hostile, "P3"))
    assert result == "SUBMITTED"
    assert page.title() != "pwned"
