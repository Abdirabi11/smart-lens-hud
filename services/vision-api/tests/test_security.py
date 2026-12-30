from __future__ import annotations

import pytest
from fastapi.testclient import TestClient
from starlette.applications import Starlette
from starlette.routing import WebSocketRoute
from starlette.websockets import WebSocket, WebSocketDisconnect

from vision_api.schemas import ErrorResponse
from vision_api.security import ALLOWED_ORIGINS, WS_POLICY_VIOLATION, LocalOnlyMiddleware

GOOD_HOSTS = ["127.0.0.1:8000", "localhost:8000", "LOCALHOST", "[::1]:8000"]
BAD_HOSTS = [
    "evil.example",
    "evil.example:8000",
    "127.0.0.1.evil.example",
    "localhost.evil.example:8000",
    "localhost@evil.example",
    "192.168.1.20:8000",
    "0.0.0.0:8000",
    "localhost:",
    "",
]
BAD_ORIGINS = [
    "http://evil.example",
    "https://localhost:3000",
    "http://localhost:3001",
    "http://localhost:3000.evil.example",
    "http://127.0.0.1:8000",
    "null",
    "",
]


# Starlette's test client ignores base_url for WebSockets and sends "testserver".
LOCAL = {"host": "127.0.0.1:8000"}


async def echo_hello(websocket: WebSocket) -> None:
    await websocket.accept()
    await websocket.send_text("hello")
    await websocket.close()


@pytest.fixture
def ws_client() -> TestClient:
    """The real stream route arrives in Phase 2, so guard a small socket here."""
    inner = Starlette(routes=[WebSocketRoute("/ws/stream", echo_hello)])
    return TestClient(LocalOnlyMiddleware(inner), base_url="http://127.0.0.1:8000")


def assert_forbidden(response_status: int, content: bytes) -> None:
    assert response_status == 403
    assert ErrorResponse.model_validate_json(content).code == "bad_origin"


def assert_socket_refused(client: TestClient, headers: dict[str, str], reason: str) -> None:
    with (
        pytest.raises(WebSocketDisconnect) as caught,
        client.websocket_connect("/ws/stream", headers=LOCAL | headers),
    ):
        pass
    assert (caught.value.code, caught.value.reason) == (WS_POLICY_VIOLATION, reason)


@pytest.mark.parametrize("host", GOOD_HOSTS)
def test_local_host_without_origin_is_allowed(client: TestClient, host: str) -> None:
    assert client.get("/health", headers={"host": host}).status_code == 200


@pytest.mark.parametrize("host", BAD_HOSTS)
def test_bad_host_is_refused(client: TestClient, host: str) -> None:
    response = client.get("/health", headers={"host": host})
    assert_forbidden(response.status_code, response.content)


def test_allowed_origin_does_not_excuse_a_bad_host(client: TestClient) -> None:
    headers = {"host": "evil.example", "origin": ALLOWED_ORIGINS[0]}
    response = client.get("/health", headers=headers)
    assert_forbidden(response.status_code, response.content)


@pytest.mark.parametrize("origin", ALLOWED_ORIGINS)
def test_hud_origin_can_read_responses(client: TestClient, origin: str) -> None:
    response = client.get("/health", headers={"origin": origin})
    assert response.status_code == 200
    assert response.headers["access-control-allow-origin"] == origin


@pytest.mark.parametrize("origin", BAD_ORIGINS)
def test_bad_origin_is_refused(client: TestClient, origin: str) -> None:
    response = client.get("/health", headers={"origin": origin})
    assert_forbidden(response.status_code, response.content)
    assert "access-control-allow-origin" not in response.headers


def test_duplicate_headers_are_refused(client: TestClient) -> None:
    headers = [("origin", ALLOWED_ORIGINS[0]), ("origin", "http://evil.example")]
    response = client.get("/health", headers=headers)
    assert_forbidden(response.status_code, response.content)


def test_unknown_paths_are_guarded_too(client: TestClient) -> None:
    response = client.post("/nope", headers={"origin": "http://evil.example"})
    assert_forbidden(response.status_code, response.content)


@pytest.mark.parametrize("headers", [{}, *({"origin": o} for o in ALLOWED_ORIGINS)])
def test_websocket_allows_local_clients(ws_client: TestClient, headers: dict[str, str]) -> None:
    with ws_client.websocket_connect("/ws/stream", headers=LOCAL | headers) as socket:
        assert socket.receive_text() == "hello"


@pytest.mark.parametrize(
    ("headers", "reason"),
    [
        *(({"origin": o}, "Origin is not allowed.") for o in BAD_ORIGINS),
        *(({"host": h}, "Host is not allowed.") for h in BAD_HOSTS),
    ],
)
def test_websocket_refuses_bad_origin_or_host(
    ws_client: TestClient, headers: dict[str, str], reason: str
) -> None:
    assert_socket_refused(ws_client, headers, reason)


def test_the_real_app_guards_websockets(client: TestClient) -> None:
    assert_socket_refused(client, {"origin": "http://evil.example"}, "Origin is not allowed.")
