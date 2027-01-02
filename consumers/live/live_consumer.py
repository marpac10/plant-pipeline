import logging
import os
import signal
import time

from confluent_kafka import Consumer, TopicPartition
from pydantic import AwareDatetime, BaseModel, Field, ValidationError
from supabase import create_client

TOPIC = "readings"
GROUP_ID = "live"
IGNORED_PLANTS = {"integration-test"}
log = logging.getLogger("live-consumer")


class Reading(BaseModel):  # contratto del messaggio su Kafka
    plant_id: str = Field(min_length=1, max_length=50)
    moisture: int = Field(ge=0, le=4095)
    pump_on: bool
    created_at: AwareDatetime  # rifiuta date senza fuso orario


def handle(msg, db, consumer) -> None:
    try:
        reading = Reading.model_validate_json(msg.value() or b"")
    except ValidationError:
        log.warning("Messaggio non valido, salto: p=%s o=%s", msg.partition(), msg.offset())
        reading = None

    if reading and reading.plant_id not in IGNORED_PLANTS:
        try:
            db.table("readings").upsert(
                reading.model_dump(mode="json"),
                on_conflict="plant_id,created_at",
                ignore_duplicates=True,
            ).execute()
        except Exception:
            log.exception("Supabase non disponibile o errore, riprovo")
            consumer.seek(TopicPartition(msg.topic(), msg.partition(), msg.offset()))
            time.sleep(5)
            return  # niente commit

    consumer.commit(message=msg, asynchronous=False)


def main() -> None:
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
    db = create_client(os.environ["SUPABASE_URL"], os.environ["SUPABASE_SECRET_KEY"])
    consumer = Consumer(
        {
            "bootstrap.servers": os.environ["KAFKA_BOOTSTRAP_SERVERS"],
            "group.id": GROUP_ID,
            "auto.offset.reset": "earliest",  # al primo avvio legge dall'inizio
            "enable.auto.commit": False,
        }
    )
    consumer.subscribe([TOPIC])

    running = True

    def stop(*_):
        nonlocal running
        running = False

    signal.signal(signal.SIGTERM, stop)  # docker stop
    signal.signal(signal.SIGINT, stop)  # Ctrl+C

    try:
        while running:
            msg = consumer.poll(1.0)  # aspetta al massimo 1 s
            if msg is None:
                continue
            if msg.error():
                log.error("Errore Kafka: %s", msg.error())
                continue
            handle(msg, db, consumer)
    finally:
        consumer.close()  # esce pulito dal gruppo


if __name__ == "__main__":
    main()
