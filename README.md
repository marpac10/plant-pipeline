# plant-pipeline

End-to-end IoT data pipeline that monitors the soil moisture of a Hypoestes plant.

> Work in progress: Databricks connectivity validated and local Kafka broker up and running. Next: ingestion API and simulator.

## Planned architecture
ESP32 / simulator → FastAPI → Kafka
- live: Supabase → Streamlit, ntfy alerts
- history: Databricks (Bronze, Silver, Gold with dbt), orchestrated by Airflow

## Setup
1. `python -m venv .venv` and `.\.venv\Scripts\Activate.ps1`
2. `pip install -r databricks/requirements.txt`
3. Copy `.env.example` to `.env` and fill in the values
4. `python databricks/check_upload.py`
5. `python databricks/check_read.py` (needs the `workspace.plant.test_read` table)
6. `pip install -r dbt/requirements.txt`, then `dotenv -f .env run -- dbt debug --project-dir dbt --profiles-dir dbt`

## Run Kafka locally
Requires Docker Desktop.

1. Start the broker: `docker compose up -d`
2. Create the topic (only the first time):
   ```bash
   docker exec -it kafka /opt/kafka/bin/kafka-topics.sh --bootstrap-server localhost:9092 --create --topic readings --partitions 3 --replication-factor 1
   ```
3. Stop it with `docker compose down` (add `-v` to also delete the data)

Clients on the host connect to `localhost:9092`, containers to `kafka:19092`.

## Run the API and simulator

Set `API_KEY` in `.env`, then:

```bash
docker compose --profile sim up -d --build
docker compose logs -f simulator
```

API docs: http://localhost:8000/docs


## Tests and CI

```powershell
pip install -r requirements-dev.txt
ruff check .
ruff format --check .
pytest
```

GitHub Actions runs lint, tests, `dbt parse` and Docker builds on every pull request.