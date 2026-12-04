from __future__ import annotations

import json
import re
import sys
from pathlib import Path

import jsonschema
import yaml

ROOT = Path(__file__).parents[1]
PP = ROOT / "power-platform"
sys.path.insert(0, str(ROOT / "scripts"))

import build_powerapps_yaml  # noqa: E402

COLUMNS = json.loads((PP / "sharepoint" / "client-enquiries.columns.json").read_text())
COLUMN_NAMES = {c["name"] for c in COLUMNS["columns"]}
APP_YAML = PP / "power-apps" / "EnquiryForm.pa.yaml"


def _controls() -> list[dict]:
    return yaml.safe_load(APP_YAML.read_text(encoding="utf-8"))


def test_app_yaml_is_up_to_date() -> None:
    generated = build_powerapps_yaml.build_controls()
    assert _controls() == generated, "Run python scripts/build_powerapps_yaml.py"


def test_app_yaml_matches_official_schema() -> None:
    schema = yaml.safe_load((ROOT / "tools" / "schemas" / "pa.schema.v3.yaml").read_text())
    document = {"Screens": {"EnquiryScreen": {"Children": _controls()}}}
    # The published schema has one malformed regex (for code components, unused here), so skip the
    # schema self-check and validate the document directly.
    errors = list(jsonschema.Draft7Validator(schema).iter_errors(document))
    assert not errors, [e.message for e in errors]


def test_every_formula_starts_with_equals() -> None:
    for item in _controls():
        ((name, control),) = item.items()
        for prop, value in control["Properties"].items():
            assert isinstance(value, str) and value.startswith("="), f"{name}.{prop}"


def test_control_names_unique_and_referenced_controls_exist() -> None:
    names = [next(iter(item)) for item in _controls()]
    assert len(names) == len(set(names)) == 22
    formulas = " ".join(v for item in _controls() for v in next(iter(item.values()))["Properties"].values())
    referenced = set(re.findall(r"\b((?:txt|dd|lbl|btn|rect)[A-Z]\w*)\b", formulas))
    assert referenced <= set(names), referenced - set(names)


def test_patch_uses_real_list_columns() -> None:
    submit = next(item["btnSubmit"] for item in _controls() if "btnSubmit" in item)["Properties"]["OnSelect"]
    record = submit[submit.index("Defaults(") :]
    fields = set(re.findall(r"^\s*(\w+):", record, re.M))
    assert fields and fields <= COLUMN_NAMES, fields - COLUMN_NAMES
    assert "'Client Enquiries'" in submit


def test_form_dropdown_values_are_understood_by_the_api() -> None:
    from intake.rules import _BUDGET_POINTS, _FORM_CATEGORY

    for service in build_powerapps_yaml.SERVICES[:-1]:
        assert service.lower() in _FORM_CATEGORY
    for budget in build_powerapps_yaml.BUDGETS[:-1]:
        assert budget.lower() in _BUDGET_POINTS


def test_docs_mention_every_list_column() -> None:
    list_doc = (PP / "sharepoint" / "README.md").read_text()
    for name in COLUMN_NAMES:
        assert f"| {name} |" in list_doc, name


def test_flow_guide_writes_only_real_columns() -> None:
    guide = (PP / "power-automate" / "README.md").read_text()
    save_table = guide[guide.index("rename **Save triage**") : guide.index("rename **Ask Praise**")]
    table_fields = set(re.findall(r"^\s*\| (\w+) \| `body\('Triage'\)", save_table, re.M))
    assert table_fields and table_fields <= COLUMN_NAMES, table_fields - COLUMN_NAMES
    api_fields = set(re.findall(r"body\('Triage'\)\?\['(\w+)'\]", guide))
    swagger = json.loads((PP / "connector" / "apiDefinition.swagger.json").read_text())
    assert api_fields <= set(swagger["definitions"]["TriageResult"]["properties"]), api_fields


def test_status_choices_used_in_guide_exist() -> None:
    status = next(c for c in COLUMNS["columns"] if c["name"] == "Status")
    guide = (PP / "power-automate" / "README.md").read_text()
    used = set(re.findall(r"Status Value: `([^`]+)`", guide))
    assert used and used <= set(status["choices"]), used - set(status["choices"])
