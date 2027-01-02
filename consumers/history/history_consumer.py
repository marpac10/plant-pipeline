import io
import logging
import os
import signal
import time
from datetime import UTC, datetime

from confluent_kafka import Consumer
from databricks.sdk import WorkspaceClient
from pydantic import AwareDatetime, BaseModel, Field, ValidationError

TOPIC = "readings"
GROUP_ID = "history"
FOLDER = "/Volumes/workspace/plant/landing/readings"
IGNORED_PLANTS = {"integration-test"}
RETRY_SECONDS = 60
log = logging.getLogger("history-consumer")


class Reading(BaseModel):  # contratto del messaggio su Kafka
    plant_id: str = Field(min_length=1, max_length=50)
    moisture: int = Field(ge=0, le=4095)
    pump_on: bool
    created_at: AwareDatetime


def parse(msg) -> str | None:
    """Ritorna la riga JSON da salvare, oppure None se il messaggio va scartato."""
    try:
        reading = Reading.model_validate_json(msg.value() or b"")
    except ValidationError:
        log.warning("Messaggio non valido, salto: p=%s o=%s", msg.partition(), msg.offset())
        return None
    if reading.plant_id in IGNORED_PLANTS:
        return None
    return reading.model_dump_json()


def flush(buffer: list[str], consumer, workspace) -> bool:
    """Carica il buffer in un file; solo se riesce fa il commit e svuota."""
    name = f"readings_{datetime.now(UTC):%Y%m%dT%H%M%S%fZ}.jsonl"
    data = "".join(f"{line}\n" for line in buffer).encode()
    try:
        workspace.files.upload(f"{FOLDER}/{name}", io.BytesIO(data), overwrite=True)
    except Exception:
        log.exception("Upload fallito, riprovo tra %s s", RETRY_SECONDS)
        return False
    consumer.commit(asynchronous=False)
    log.info("Caricato %s (%s righe)", name, len(buffer))
    buffer.clear()
    return True


def main() -> None:
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
    flush_seconds = int(os.environ.get("FLUSH_SECONDS", "3600"))
    workspace = WorkspaceClient()  # legge DATABRICKS_HOST e DATABRICKS_TOKEN
    consumer = Consumer(
        {
            "bootstrap.servers": os.environ["KAFKA_BOOTSTRAP_SERVERS"],
            "group.id": GROUP_ID,
            "auto.offset.reset": "earliest",
            "enable.auto.commit": False,
        }
    )
    consumer.subscribe([TOPIC])

    running = True

    def stop(*_):
        nonlocal running
        running = False

    signal.signal(signal.SIGTERM, stop)
    signal.signal(signal.SIGINT, stop)

    buffer: list[str] = []
    deadline = 0.0
    try:
        while running:
            msg = consumer.poll(1.0)
            if msg is not None:
                if msg.error():
                    log.error("Errore Kafka: %s", msg.error())
                elif line := parse(msg):
                    if not buffer:  # il timer parte dalla prima riga
                        deadline = time.monotonic() + flush_seconds
                    buffer.append(line)
            if buffer and time.monotonic() >= deadline:
                if not flush(buffer, consumer, workspace):
                    deadline = time.monotonic() + RETRY_SECONDS
    finally:
        if buffer:  # allo spegnimento non aspetta l'ora
            flush(buffer, consumer, workspace)
        consumer.close()


if __name__ == "__main__":
    main()
