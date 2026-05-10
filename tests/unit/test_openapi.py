"""FastAPI metadata smoke tests."""


def test_openapi_json_available() -> None:
    from fastapi.testclient import TestClient

    from app.main import app

    client = TestClient(app)
    r = client.get("/openapi.json")
    assert r.status_code == 200
    assert r.json()["info"]["title"] == "Wine ML Service"
