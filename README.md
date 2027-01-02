# plant-pipeline

End-to-end IoT data pipeline that monitors the soil moisture of a Hypoestes plant.

> Work in progress: ingestion (API, simulator, Kafka), the live consumer and the Streamlit dashboard are in place. Next: historical consumer.

## Architecture
ESP32 (planned) / simulator → FastAPI → Kafka
- live: consumer → Supabase → Streamlit
- history (planned): Databricks (Bronze, Silver, Gold with dbt), orchestrated by Airflow

Watering notifications are handled by Blynk, directly from the ESP32.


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

## Run the live consumer

1. Create a Supabase project and run `consumers/live/schema.sql` in the SQL Editor
2. Set `SUPABASE_URL` and `SUPABASE_SECRET_KEY` (server side only) in `.env`
3. Start the stack:
   ```bash
   docker compose --profile sim --profile live up -d --build
   docker compose logs -f consumer-live
   ```
4. Stop it with `docker compose --profile sim --profile live down`

## Run the dashboard

1. Run `consumers/live/schema.sql` (it includes the read-only policy)
2. Create `.streamlit/secrets.toml` with `SUPABASE_URL` and `SUPABASE_PUBLISHABLE_KEY`
3. `pip install -r dashboard/requirements.txt`
4. `streamlit run dashboard/app.py`

## Tests and CI

```powershell
pip install -r requirements-dev.txt
ruff check .
ruff format --check .
pytest
```

GitHub Actions runs lint, tests, `dbt parse` and Docker builds on every pull request.
Integration test (needs the stack running): `dotenv -f .env run -- pytest -v -m integration`
The history consumer uploads hourly JSON Lines files to a Databricks Volume (Compose profile "history").
Databricks jobs load the files into Bronze (Auto Loader) and deduplicate them into Silver (Delta MERGE).