import io
from dotenv import load_dotenv
from databricks.sdk import WorkspaceClient

load_dotenv()            # legge .env
w = WorkspaceClient()    # prende da solo DATABRICKS_HOST e DATABRICKS_TOKEN

folder = "/Volumes/workspace/plant/landing"
data = io.BytesIO(b'{"plant_id":"test","moisture":1500}\n')  # file finto in memoria

w.files.upload(f"{folder}/test.json", data, overwrite=True)

for f in w.files.list_directory_contents(folder):
    print(f.path, f.file_size)