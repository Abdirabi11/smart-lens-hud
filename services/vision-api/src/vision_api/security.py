"""Host and Origin checks for every HTTP request and WebSocket handshake.

The Host check stops DNS rebinding. The Origin check stops other websites from reading the
camera, which CORS alone does not do because it does not apply to WebSockets.
"""

from __future__ import annotations

import re

from starlette.datastructures import Headers
from starlette.responses import JSONResponse
from starlette.types import ASGIApp, Receive, Scope, Send

from vision_api.schemas import ErrorResponse

ALLOWED_ORIGINS = ("http://localhost:3000", "http://127.0.0.1:3000")
LOCAL_HOST = re.compile(r"(?:localhost|127\.0\.0\.1|\[::1\])(?::[0-9]{1,5})?", re.IGNORECASE)
WS_POLICY_VIOLATION = 1008


def rejection_reason(headers: Headers) -> str | None:
    """Return why a request is refused, or None when it is allowed."""
    hosts = headers.getlist("host")
    if len(hosts) != 1 or LOCAL_HOST.fullmatch(hosts[0]) is None:
        return "Host is not allowed."
    # No Origin means a non-browser client or a same-origin GET. The local Host is enough.
    origins = headers.getlist("origin")
    if origins and (len(origins) != 1 or origins[0] not in ALLOWED_ORIGINS):
        return "Origin is not allowed."
    return None


class LocalOnlyMiddleware:
    """Plain ASGI, because Starlette's BaseHTTPMiddleware skips WebSockets."""

    def __init__(self, app: ASGIApp) -> None:
        self.app = app

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        if scope["type"] not in ("http", "websocket"):
            await self.app(scope, receive, send)
            return

        reason = rejection_reason(Headers(scope=scope))
        if reason is None:
            await self.app(scope, receive, send)
        elif scope["type"] == "websocket":
            # Closing before accepting makes the server answer the handshake with HTTP 403.
            await send({"type": "websocket.close", "code": WS_POLICY_VIOLATION, "reason": reason})
        else:
            body = ErrorResponse(code="bad_origin", message=reason)
            response = JSONResponse(body.model_dump(mode="json"), status_code=403)
            await response(scope, receive, send)
