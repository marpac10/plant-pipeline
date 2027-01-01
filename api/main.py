import json
import os
import secrets
from contextlib import asynccontextmanager
from datetime import UTC, datetime

from confluent_kafka import Producer
from fastapi import Depends, FastAPI, HTTPException, Request
from fastapi.security import APIKeyHeader
from pydantic import BaseModel, Field

TOPIC = "readings"
api_key_header = APIKeyHeader(name="X-API-Key", auto_error=False)


class Reading(BaseModel):
    plant_id: str = Field(min_length=1, max_length=50)
    moisture: int = Field(ge=0, le=4095)
    pump_on: bool = False


@asynccontextmanager
async def lifespan(app: FastAPI):
    api_key = os.environ.get("API_KEY")
    if not api_key:
        raise RuntimeError("API_KEY non impostata")
    app.state.api_key = api_key
    app.state.producer = Producer(
        {
            "bootstrap.servers": os.environ.get("KAFKA_BOOTSTRAP_SERVERS", "localhost:9092"),
            "acks": "all",
            "broker.address.family": "v4",
            "message.timeout.ms": 5000,
        }
    )
    yield
    app.state.producer.flush(5)


app = FastAPI(title="plant-pipeline API", lifespan=lifespan)


def check_api_key(request: Request, key: str | None = Depends(api_key_header)) -> None:
    expected = request.app.state.api_key
    if key is None or not secrets.compare_digest(key.encode(), expected.encode()):
        raise HTTPException(status_code=401, detail="API key non valida")


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}


@app.post("/readings", status_code=202, dependencies=[Depends(check_api_key)])
def create_reading(reading: Reading, request: Request) -> dict[str, str]:
    event = reading.model_dump()
    event["created_at"] = datetime.now(UTC).isoformat()
    errors = []

    def on_delivery(err, msg):
        if err is not None:
            errors.append(err)

    producer = request.app.state.producer
    try:
        producer.produce(
            TOPIC, key=reading.plant_id, value=json.dumps(event), on_delivery=on_delivery
        )
        pending = producer.flush(6)
    except BufferError:
        raise HTTPException(status_code=503, detail="Coda Kafka piena") from None

    if errors or pending:
        raise HTTPException(status_code=503, detail="Kafka non disponibile")
    return {"created_at": event["created_at"]}
