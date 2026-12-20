
import pytest

from main import app, init_db


@pytest.fixture
def client(tmp_path):
    database_path = tmp_path / "test_banking.db"

    app.config["TESTING"] = True
    app.config["DATABASE_PATH"] = str(database_path)

    init_db()

    with app.test_client() as client:
        yield client


def test_health_endpoint(client):
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json["status"] == "UP"


def test_create_transaction(client):
    response = client.post(
        "/transactions",
        json={"amount": 5000, "type": "credit"}
    )

    assert response.status_code == 201
    assert response.json["transaction"]["amount"] == 5000


def test_invalid_transaction(client):
    response = client.post(
        "/transactions",
        json={"amount": -500, "type": "credit"}
    )

    assert response.status_code == 400


def test_get_transactions(client):
    response = client.get("/transactions")

    assert response.status_code == 200
    assert response.json["count"] == 0


def test_transaction_persistence(client):
    create_response = client.post(
        "/transactions",
        json={"amount": 5000, "type": "credit"}
    )

    assert create_response.status_code == 201

    get_response = client.get("/transactions")

    assert get_response.status_code == 200
    assert get_response.json["count"] == 1
    assert get_response.json["transactions"][0]["amount"] == 5000
