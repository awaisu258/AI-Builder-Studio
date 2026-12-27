import pytest
from fastapi.testclient import TestClient

from app.main import app

client = TestClient(app)


def test_health_returns_ok() -> None:
    response = client.get("/api/health")

    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


def test_hello_uses_default_name() -> None:
    response = client.get("/api/hello")

    assert response.status_code == 200
    assert response.json() == {"message": "Hello, builder!"}


def test_hello_uses_supplied_name() -> None:
    response = client.get("/api/hello", params={"name": "Ada Lovelace"})

    assert response.status_code == 200
    assert response.json() == {"message": "Hello, Ada Lovelace!"}


def test_hello_normalizes_whitespace() -> None:
    response = client.get("/api/hello", params={"name": "  Ada   Lovelace  "})

    assert response.status_code == 200
    assert response.json() == {"message": "Hello, Ada Lovelace!"}


@pytest.mark.parametrize("name", ["", "   ", "\t\n"])
def test_hello_rejects_blank_names(name: str) -> None:
    response = client.get("/api/hello", params={"name": name})

    assert response.status_code == 422


def test_hello_rejects_names_over_50_characters() -> None:
    response = client.get("/api/hello", params={"name": "a" * 51})

    assert response.status_code == 422
