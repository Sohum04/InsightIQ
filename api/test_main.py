from fastapi.testclient import TestClient

from api.main import app

client = TestClient(app)


def test_health_contract():
    response = client.get("/api/health")
    assert response.status_code == 200
    assert response.json() == {"status": "ok", "service": "insightiq"}


def test_health_rejects_writes():
    assert client.post("/api/health").status_code == 405
