import json

import main
import pytest
from fastapi.testclient import TestClient

HEADERS = {"X-API-Key": "test-key"}
READING = {"plant_id": "hypoestes-test", "moisture": 1500}


class FakeProducer:
    def __init__(self, config):
        self.messages = []
        self.pending = 0  # > 0 simula Kafka che non risponde

    def produce(self, topic, key, value, on_delivery):
        self.messages.append((topic, key, value))

    def flush(self, timeout):
        return self.pending


@pytest.fixture
def client(monkeypatch):
    monkeypatch.setenv("API_KEY", "test-key")
    monkeypatch.setattr(main, "Producer", FakeProducer)
    with TestClient(main.app) as test_client:  # il with esegue il lifespan
        yield test_client


def test_valid_reading_is_produced(client):
    response = client.post("/readings", json=READING, headers=HEADERS)
    assert response.status_code == 202
    topic, key, value = client.app.state.producer.messages[0]
    assert (topic, key) == ("readings", "hypoestes-test")
    assert json.loads(value) == {
        **READING,
        "pump_on": False,
        "created_at": response.json()["created_at"],
    }


def test_wrong_api_key(client):
    response = client.post("/readings", json=READING, headers={"X-API-Key": "nope"})
    assert response.status_code == 401
    assert client.app.state.producer.messages == []


def test_moisture_out_of_range(client):
    response = client.post("/readings", json={**READING, "moisture": 5000}, headers=HEADERS)
    assert response.status_code == 422


def test_kafka_unavailable(client):
    client.app.state.producer.pending = 1
    response = client.post("/readings", json=READING, headers=HEADERS)
    assert response.status_code == 503
