import json
from unittest.mock import MagicMock

import history_consumer

VALID = {
    "plant_id": "p1",
    "moisture": 1500,
    "pump_on": False,
    "created_at": "2027-01-02T10:00:00Z",
}


def message(payload):
    msg = MagicMock()
    msg.value.return_value = json.dumps(payload).encode()
    return msg


def test_parse_valid():
    assert json.loads(history_consumer.parse(message(VALID)))["plant_id"] == "p1"


def test_parse_skips_invalid_and_ignored():
    assert history_consumer.parse(message({"moisture": 1})) is None
    assert history_consumer.parse(message(VALID | {"plant_id": "integration-test"})) is None


def test_flush_uploads_then_commits():
    buffer, consumer, workspace = ["{}"], MagicMock(), MagicMock()
    assert history_consumer.flush(buffer, consumer, workspace)
    workspace.files.upload.assert_called_once()
    consumer.commit.assert_called_once()
    assert buffer == []


def test_flush_error_keeps_buffer():
    buffer, consumer, workspace = ["{}"], MagicMock(), MagicMock()
    workspace.files.upload.side_effect = RuntimeError("down")
    assert not history_consumer.flush(buffer, consumer, workspace)
    consumer.commit.assert_not_called()
    assert buffer == ["{}"]
