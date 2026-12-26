from fastapi.testclient import TestClient

from backend.main import api


def test_home() -> None:
    client = TestClient(api)

    response = client.get("/")

    assert response.status_code == 200
    assert response.json() == {"message": "Welcome to AI Builder Studio"}
