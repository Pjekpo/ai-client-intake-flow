from __future__ import annotations

import json
import sys
from pathlib import Path

from openapi_spec_validator import validate

ROOT = Path(__file__).parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

from build_connector import API_PROPERTIES, build_definition  # noqa: E402

CONNECTOR = ROOT / "power-platform" / "connector"


def test_committed_swagger_is_valid_openapi_2() -> None:
    definition = json.loads((CONNECTOR / "apiDefinition.swagger.json").read_text())
    assert definition["swagger"] == "2.0"  # Power Platform custom connectors only accept OpenAPI 2.0
    validate(definition)


def test_committed_swagger_matches_models() -> None:
    """Fails if the models change and scripts/build_connector.py was not re-run."""
    committed = json.loads((CONNECTOR / "apiDefinition.swagger.json").read_text())
    generated = build_definition(committed["host"])
    assert committed == generated


def test_committed_api_properties_match() -> None:
    assert json.loads((CONNECTOR / "apiProperties.json").read_text()) == API_PROPERTIES


def test_every_property_has_a_display_name() -> None:
    definition = build_definition("example.com")
    for name, schema in definition["definitions"].items():
        for prop, details in schema["properties"].items():
            assert details.get("x-ms-summary"), f"{name}.{prop} has no x-ms-summary"
