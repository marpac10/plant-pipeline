import json
from unittest.mock import MagicMock

import live_consumer

VALID = {
    "plant_id": "p1",
    "moisture": 1500,
    "pump_on": False,
    "created_at": "2027-01-02T10:00:00Z",
}


def run(payload, db):
    msg, consumer = MagicMock(), MagicMock()
    msg.value.return_value = json.dumps(payload).encode()
    msg.topic.return_value, msg.partition.return_value, msg.offset.return_value = "readings", 0, 5
    live_consumer.handle(msg, db, consumer)
    return consumer


def test_valid_is_saved_and_committed():
    db = MagicMock()
    consumer = run(VALID, db)
    db.table.assert_called_once_with("readings")
    consumer.commit.assert_called_once()


def test_invalid_is_skipped():
    db = MagicMock()
    consumer = run({"moisture": 1}, db)
    db.table.assert_not_called()
    consumer.commit.assert_called_once()


def test_db_error_rewinds(monkeypatch):
    monkeypatch.setattr(live_consumer.time, "sleep", lambda _: None)
    db = MagicMock()
    db.table.side_effect = RuntimeError("down")
    consumer = run(VALID, db)
    consumer.seek.assert_called_once()
    consumer.commit.assert_not_called()
