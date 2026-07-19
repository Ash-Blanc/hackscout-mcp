"""Interim HTTP bearer auth for remote MCP (pre-Clerk)."""

from __future__ import annotations

from starlette.middleware.base import BaseHTTPMiddleware, RequestResponseEndpoint
from starlette.requests import Request
from starlette.responses import JSONResponse, Response


class BearerTokenMiddleware(BaseHTTPMiddleware):
    """Require Authorization: Bearer <token> on MCP routes when a token is configured.

    Health checks stay open. When expected_token is empty, all routes pass
    (local/dev only — do not expose publicly without a token).
    """

    def __init__(self, app, expected_token: str = "", mcp_path: str = "/mcp") -> None:
        super().__init__(app)
        self.expected_token = expected_token.strip()
        self.mcp_path = mcp_path.rstrip("/") or "/mcp"

    async def dispatch(self, request: Request, call_next: RequestResponseEndpoint) -> Response:
        if not self.expected_token:
            return await call_next(request)

        path = request.url.path.rstrip("/") or "/"
        # Public probes only
        if path in {"/health", "/"} or path.endswith("/health"):
            return await call_next(request)

        # Protect MCP endpoint (and any subpaths)
        if path == self.mcp_path or path.startswith(self.mcp_path + "/"):
            auth = request.headers.get("authorization", "")
            if auth != f"Bearer {self.expected_token}":
                return JSONResponse(
                    {"error": "unauthorized", "hint": "Send Authorization: Bearer <HACKSCOUT_BEARER_TOKEN>"},
                    status_code=401,
                    headers={"WWW-Authenticate": "Bearer"},
                )

        return await call_next(request)
