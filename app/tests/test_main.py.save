import pytest
from main import app, transactions


@pytest.fixture
def client():
    app.config["TESTING"] = True
    transactions.clear()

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
