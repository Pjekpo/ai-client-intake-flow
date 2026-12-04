# Generates the Power Platform custom connector files (Swagger 2.0) from the API's Pydantic models.
# Run: python scripts/build_connector.py --host your-service.onrender.com
from __future__ import annotations

import argparse
import json
import sys
from copy import deepcopy
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from intake.models import EnquiryIn, TriageResult  # noqa: E402

OUT_DIR = ROOT / "power-platform" / "connector"
DEFAULT_HOST = "upward-forge-intake.onrender.com"
IMPORTANT = {"name", "email", "message", "company", "service_interest", "budget", "enquiry_id"}


def to_swagger2(schema: dict[str, Any]) -> dict[str, Any]:
    """Convert a Pydantic (JSON Schema 2020-12) object schema into a Swagger 2.0 definition."""
    out: dict[str, Any] = {"type": "object", "properties": {}}
    if schema.get("description"):
        out["description"] = schema["description"]
    for name, prop in schema["properties"].items():
        prop = deepcopy(prop)
        nullable = False
        if "anyOf" in prop:
            options = [option for option in prop.pop("anyOf") if option.get("type") != "null"]
            nullable = len(options) == 1
            prop.update(options[0])
        title = prop.pop("title", None)
        prop.pop("default", None)
        converted: dict[str, Any] = {
            k: v
            for k, v in prop.items()
            if k in {"type", "format", "enum", "items", "description", "maxLength", "minLength", "minimum", "maximum"}
        }
        if "const" in prop:
            converted["enum"] = [prop["const"]]
        if title:
            converted["x-ms-summary"] = title
        if nullable:
            converted["x-nullable"] = True
        if name in IMPORTANT:
            converted["x-ms-visibility"] = "important"
        out["properties"][name] = converted
    if schema.get("required"):
        out["required"] = schema["required"]
    return out


def build_definition(host: str) -> dict[str, Any]:
    return {
        "swagger": "2.0",
        "info": {
            "title": "Upward Forge Intake",
            "description": "Classifies and summarises client enquiries and drafts a reply for approval.",
            "version": "1.0",
            "contact": {"name": "Praise Ekpo"},
        },
        "host": host,
        "basePath": "/",
        "schemes": ["https"],
        "consumes": ["application/json"],
        "produces": ["application/json"],
        "paths": {
            "/v1/triage": {
                "post": {
                    "operationId": "TriageEnquiry",
                    "summary": "Triage an enquiry",
                    "description": "Classify and summarise a client enquiry, score the lead and draft a reply.",
                    "x-ms-visibility": "important",
                    "parameters": [
                        {
                            "name": "body",
                            "in": "body",
                            "required": True,
                            "schema": {"$ref": "#/definitions/EnquiryIn"},
                        }
                    ],
                    "responses": {
                        "200": {"description": "Triage result", "schema": {"$ref": "#/definitions/TriageResult"}},
                        "401": {"description": "Missing or invalid API key"},
                        "413": {"description": "Request body is too large"},
                        "422": {"description": "The enquiry failed validation"},
                        "429": {"description": "Too many requests"},
                    },
                }
            }
        },
        "definitions": {
            "EnquiryIn": to_swagger2(EnquiryIn.model_json_schema()),
            "TriageResult": to_swagger2(TriageResult.model_json_schema(mode="serialization")),
        },
        "securityDefinitions": {"api_key": {"type": "apiKey", "in": "header", "name": "X-API-Key"}},
        "security": [{"api_key": []}],
        "tags": [],
    }


API_PROPERTIES = {
    "properties": {
        "connectionParameters": {
            "api_key": {
                "type": "securestring",
                "uiDefinition": {
                    "displayName": "API key",
                    "description": "The INTAKE_API_KEY value set on the intake API.",
                    "tooltip": "The INTAKE_API_KEY value set on the intake API.",
                    "constraints": {"tabIndex": 2, "clearText": False, "required": "true"},
                },
            }
        },
        "iconBrandColor": "#1F3A5F",
        "capabilities": [],
        "publisher": "Upward Forge",
        "stackOwner": "Upward Forge",
    }
}


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--host", default=DEFAULT_HOST, help="Public host name of the deployed API, no https://")
    args = parser.parse_args()
    host = args.host.removeprefix("https://").removeprefix("http://").rstrip("/")
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    (OUT_DIR / "apiDefinition.swagger.json").write_text(json.dumps(build_definition(host), indent=2) + "\n")
    (OUT_DIR / "apiProperties.json").write_text(json.dumps(API_PROPERTIES, indent=2) + "\n")
    print(f"Wrote connector files for host {host} to {OUT_DIR.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
