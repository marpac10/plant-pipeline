import os
from databricks import sql
from dotenv import load_dotenv

load_dotenv()
host = os.environ["DATABRICKS_HOST"].replace("https://", "").rstrip("/")

with sql.connect(server_hostname=host,
                 http_path=os.environ["DATABRICKS_HTTP_PATH"],
                 access_token=os.environ["DATABRICKS_TOKEN"]) as conn:
    with conn.cursor() as cur:    # with chiude tutto da solo
        cur.execute("SELECT plant_id, moisture FROM workspace.plant.test_read")
        for row in cur.fetchall():
            print(row.plant_id, row.moisture)