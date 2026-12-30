# plant-pipeline

End-to-end IoT data pipeline that monitors the soil moisture of a Hypoestes plant.

> Work in progress: currently validating the Databricks connectivity.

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