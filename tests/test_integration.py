import json
import os
import time
import uuid

import httpx
import pytest
from confluent_kafka import Consumer

pytestmark = pytest.mark.integration  # marca tutti i test del file


def test_reading_reaches_kafka():
    response = httpx.post(
        "http://localhost:8000/readings",
        json={"plant_id": "integration-test", "moisture": 1500},
        headers={"X-API-Key": os.environ["API_KEY"]},
        timeout=10,
    )
    assert response.status_code == 202
    created_at = response.json()["created_at"]

    consumer = Consumer(
        {
            "bootstrap.servers": "localhost:9092",
            "group.id": f"test-{uuid.uuid4()}",  # gruppo nuovo a ogni run
            "auto.offset.reset": "earliest",  # legge dall'inizio
        }
    )
    consumer.subscribe(["readings"])
    try:
        deadline = time.time() + 30
        while time.time() < deadline:
            msg = consumer.poll(1)
            if msg and not msg.error() and created_at.encode() in msg.value():
                assert json.loads(msg.value())["plant_id"] == "integration-test"
                return
        pytest.fail("messaggio non arrivato su Kafka")
    finally:
        consumer.close()
