"""FastAPI app. Power Automate calls POST /v1/triage through the custom connector."""

from __future__ import annotations

import hashlib
import hmac
import logging
import threading
import time
from collections import defaultdict, deque
from collections.abc import Callable
from pathlib import Path
from typing import Any

from fastapi import FastAPI, Request
from fastapi.responses import HTMLResponse, JSONResponse

from . import __version__
from .config import Settings, get_settings
from .engine import make_openai_client, triage_enquiry
from .models import EnquiryIn, TriageResult

SECURITY_HEADERS = {
    "Cache-Control": "no-store",
    "X-Content-Type-Options": "nosniff",
    "Referrer-Policy": "no-referrer",
    "X-Frame-Options": "DENY",
}
OPEN_PATHS = {"/health", "/demo/legacy-crm"}
# The demo "legacy CRM" page the desktop RPA flow types into. In the Docker image it is copied to /app/demo;
# when running from the repo it is read from power-platform/.
DEMO_CRM_CANDIDATES = (
    Path("/app/demo/legacy-crm.html"),
    Path(__file__).resolve().parents[1] / "power-platform" / "desktop-flow" / "legacy-crm" / "index.html",
)
DOC_PATHS = {"/docs", "/openapi.json", "/docs/oauth2-redirect"}


class RateLimiter:
    """Sliding one-minute window per caller, kept in memory."""

    def __init__(self) -> None:
        self._hits: dict[str, deque[float]] = defaultdict(deque)
        self._lock = threading.Lock()

    def allow(self, key: str, limit: int, window: float = 60.0) -> tuple[bool, int]:
        now = time.monotonic()
        with self._lock:
            hits = self._hits[key]
            while hits and now - hits[0] >= window:
                hits.popleft()
            if len(hits) >= limit:
                return False, max(1, int(window - (now - hits[0])))
            hits.append(now)
            return True, 0


def _error(status: int, detail: str, headers: dict[str, str] | None = None) -> JSONResponse:
    response = JSONResponse(status_code=status, content={"detail": detail}, headers=headers)
    for name, value in SECURITY_HEADERS.items():
        response.headers.setdefault(name, value)
    return response


def _provided_key(request: Request) -> str | None:
    key = request.headers.get("X-API-Key", "").strip()
    if key:
        return key
    auth = request.headers.get("Authorization", "")
    if auth.lower().startswith("bearer "):
        return auth[7:].strip() or None
    return None


def create_app(settings: Settings | None = None, client_factory: Callable[[Settings], Any] | None = None) -> FastAPI:
    settings = settings or get_settings()
    logging.basicConfig(level=settings.LOG_LEVEL, format="%(asctime)s %(levelname)s %(name)s %(message)s")
    client = (client_factory or make_openai_client)(settings)
    limiter = RateLimiter()

    app = FastAPI(
        title="Upward Forge Intake API",
        version=__version__,
        description="Classifies and summarises client enquiries and drafts a reply for approval.",
        docs_url="/docs" if settings.INTAKE_ENABLE_DOCS else None,
        redoc_url=None,
        openapi_url="/openapi.json" if settings.INTAKE_ENABLE_DOCS else None,
    )

    @app.middleware("http")
    async def guard(request: Request, call_next):
        path = request.url.path
        if path not in OPEN_PATHS and not (settings.INTAKE_ENABLE_DOCS and path in DOC_PATHS):
            length = request.headers.get("content-length")
            if length and length.isdigit() and int(length) > settings.MAX_BODY_BYTES:
                return _error(413, "Request body is too large.")
            if not settings.INTAKE_API_KEY:
                return _error(503, "The server has no API key configured.")
            key = _provided_key(request)
            if not key or not hmac.compare_digest(key.encode(), settings.INTAKE_API_KEY.encode()):
                return _error(401, "Missing or invalid API key.")
            caller = hashlib.sha256(key.encode()).hexdigest()[:16]
            allowed, retry_after = limiter.allow(caller, settings.RATE_LIMIT_PER_MINUTE)
            if not allowed:
                return _error(429, "Too many requests.", {"Retry-After": str(retry_after)})
        response = await call_next(request)
        for name, value in SECURITY_HEADERS.items():
            response.headers.setdefault(name, value)
        return response

    @app.get("/demo/legacy-crm", include_in_schema=False)
    def legacy_crm() -> HTMLResponse:
        page = next((path for path in DEMO_CRM_CANDIDATES if path.is_file()), None)
        if page is None:
            return HTMLResponse("Demo page not found.", status_code=404)
        return HTMLResponse(page.read_text(encoding="utf-8"))

    @app.get("/health", include_in_schema=False)
    def health() -> dict[str, Any]:
        return {"status": "ok", "ai_enabled": client is not None}

    @app.post(
        "/v1/triage",
        response_model=TriageResult,
        operation_id="TriageEnquiry",
        summary="Triage an enquiry",
        description="Classify and summarise a client enquiry, score the lead and draft a reply for approval.",
    )
    def triage(enquiry: EnquiryIn) -> TriageResult:
        return triage_enquiry(enquiry, settings, client)

    return app


def app_factory() -> FastAPI:
    """Entry point for uvicorn: `uvicorn intake.app:app_factory --factory`."""
    return create_app()
