from __future__ import annotations

import json
from pathlib import Path

import jsonschema
from fastapi.testclient import TestClient

from intake.app import create_app

from .conftest import API_KEY, FakeClient, llm_result, make_settings

SWAGGER = json.loads((Path(__file__).parents[1] / "power-platform/connector/apiDefinition.swagger.json").read_text())


def _swagger_schema(name: str) -> dict:
    """Swagger 2.0 definition as plain JSON Schema (x-nullable becomes a null type)."""
    schema = json.loads(json.dumps(SWAGGER["definitions"][name]))
    for prop in schema["properties"].values():
        if prop.pop("x-nullable", False):
            prop["type"] = [prop["type"], "null"]
    return schema


def test_health_is_open(client: TestClient) -> None:
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json() == {"status": "ok", "ai_enabled": False}


def test_triage_requires_api_key(client: TestClient, enquiry_payload: dict) -> None:
    assert client.post("/v1/triage", json=enquiry_payload).status_code == 401
    wrong = client.post("/v1/triage", json=enquiry_payload, headers={"X-API-Key": "nope"})
    assert wrong.status_code == 401


def test_bearer_token_also_works(client: TestClient, enquiry_payload: dict) -> None:
    response = client.post("/v1/triage", json=enquiry_payload, headers={"Authorization": f"Bearer {API_KEY}"})
    assert response.status_code == 200


def test_server_without_key_refuses(enquiry_payload: dict) -> None:
    client = TestClient(create_app(make_settings(INTAKE_API_KEY=None)))
    assert client.post("/v1/triage", json=enquiry_payload, headers={"X-API-Key": "x"}).status_code == 503


def test_triage_response_matches_connector_schema(client: TestClient, enquiry_payload: dict) -> None:
    response = client.post("/v1/triage", json=enquiry_payload, headers={"X-API-Key": API_KEY})
    assert response.status_code == 200
    body = response.json()
    jsonschema.validate(body, _swagger_schema("TriageResult"))
    assert body["enquiry_id"] == "17"
    assert body["category"] == "AI automation"
    assert body["engine"] == "rules"
    assert body["reply_body_text"].startswith("Hi Sarah,")
    assert response.headers["X-Content-Type-Options"] == "nosniff"


def test_request_examples_match_connector_schema(enquiry_payload: dict) -> None:
    jsonschema.validate(enquiry_payload, _swagger_schema("EnquiryIn"))


def test_validation_errors(client: TestClient, enquiry_payload: dict) -> None:
    headers = {"X-API-Key": API_KEY}
    bad_email = {**enquiry_payload, "email": "not-an-email"}
    assert client.post("/v1/triage", json=bad_email, headers=headers).status_code == 422
    blank_message = {**enquiry_payload, "message": "   "}
    assert client.post("/v1/triage", json=blank_message, headers=headers).status_code == 422
    unknown_field = {**enquiry_payload, "is_admin": True}
    assert client.post("/v1/triage", json=unknown_field, headers=headers).status_code == 422


def test_body_size_limit(client: TestClient, enquiry_payload: dict) -> None:
    huge = {**enquiry_payload, "message": "x" * 40_000}
    response = client.post("/v1/triage", json=huge, headers={"X-API-Key": API_KEY})
    assert response.status_code == 413


def test_rate_limit(enquiry_payload: dict) -> None:
    client = TestClient(create_app(make_settings(RATE_LIMIT_PER_MINUTE=2)))
    headers = {"X-API-Key": API_KEY}
    codes = [client.post("/v1/triage", json=enquiry_payload, headers=headers).status_code for _ in range(3)]
    assert codes == [200, 200, 429]


def test_openai_engine_used_when_client_present(enquiry_payload: dict) -> None:
    fake = FakeClient(llm_result())
    app = create_app(make_settings(OPENAI_API_KEY="sk-test"), client_factory=lambda _: fake)
    client = TestClient(app)
    assert client.get("/health").json()["ai_enabled"] is True
    body = client.post("/v1/triage", json=enquiry_payload, headers={"X-API-Key": API_KEY}).json()
    assert body["engine"] == "openai"
    assert body["model"] == "gpt-6-luna"
    assert body["needs_human_review"] is False
    call = fake.responses.calls[0]
    assert call["store"] is False
    assert "Sarah.Jones@example.com".lower() not in call["input"][0]["content"].lower()


def test_docs_hidden_by_default(client: TestClient) -> None:
    assert client.get("/docs", headers={"X-API-Key": API_KEY}).status_code == 404


def test_demo_legacy_crm_is_served_without_a_key(client: TestClient) -> None:
    response = client.get("/demo/legacy-crm")
    assert response.status_code == 200
    assert response.headers["content-type"].startswith("text/html")
    assert 'id="fullName"' in response.text and 'id="saveBtn"' in response.text
