import pytest
from fastapi.testclient import TestClient
from starlette.websockets import WebSocketDisconnect

from app.main import app


def test_login_and_me(client):
    r = client.post(
        "/auth/login", json={"email": "Viewer@Coldchain.demo ", "password": "viewer-demo"}
    )
    assert r.status_code == 200
    body = r.json()
    assert body["role"] == "viewer"
    assert set(body) == {"token", "email", "role", "expiresAt"}

    me = client.get("/auth/me", headers={"Authorization": f"Bearer {body['token']}"})
    assert me.json() == {"email": "viewer@coldchain.demo", "role": "viewer"}


def test_wrong_password_and_unknown_user_get_the_same_error(client):
    wrong = client.post("/auth/login", json={"email": "viewer@coldchain.demo", "password": "nope"})
    unknown = client.post("/auth/login", json={"email": "ghost@example.com", "password": "x"})
    assert wrong.status_code == unknown.status_code == 401
    assert wrong.json() == unknown.json()


def test_data_requires_a_session(client):
    with TestClient(app) as anonymous:
        for path in ("/shipments", "/alerts", "/kpis"):
            assert anonymous.get(path).status_code == 401

    bad = {"Authorization": "Bearer not-a-token"}
    assert client.get("/shipments", headers=bad).status_code == 401


def test_viewers_can_read_but_not_act(client, viewer_headers, ingest):
    assert client.get("/shipments", headers=viewer_headers).status_code == 200

    ingest(door=True)
    alert_id = client.get("/alerts?status=open").json()[0]["id"]
    r = client.patch(f"/alerts/{alert_id}", json={"acknowledged": True}, headers=viewer_headers)
    assert r.status_code == 403

    r = client.post("/assistant/ask", json={"question": "hi"}, headers=viewer_headers)
    assert r.status_code == 403


def test_websocket_rejects_missing_or_bad_tokens(client):
    for url in ("/ws/live", "/ws/live?token=bad"):
        with pytest.raises(WebSocketDisconnect), client.websocket_connect(url):
            pass
