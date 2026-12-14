from fastapi.testclient import TestClient

from app.main import app


def test_live_health_is_public():
    response = TestClient(app).get("/api/v1/health/live")
    assert response.status_code == 200
    assert response.json()["status"] == "ok"


def test_authenticated_endpoint_rejects_missing_token():
    response = TestClient(app).get("/api/v1/auth/me")
    assert response.status_code == 401

