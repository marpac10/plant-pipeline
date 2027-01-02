# Databricks notebook source
# Bronze: carica i file JSONL del Volume in una tabella Delta, così come arrivano.
from pyspark.sql import SparkSession
from pyspark.sql import functions as F

spark = SparkSession.builder.getOrCreate()

SOURCE = "/Volumes/workspace/plant/landing/readings"
CHECKPOINT = "/Volumes/workspace/plant/checkpoints/bronze"
TABLE = "workspace.plant.bronze_readings"
SCHEMA = "plant_id STRING, moisture INT, pump_on BOOLEAN, created_at STRING"

# COMMAND ----------

spark.sql("CREATE VOLUME IF NOT EXISTS workspace.plant.checkpoints")

# COMMAND ----------

raw = (
    spark.readStream.format("cloudFiles")  # Auto Loader
    .option("cloudFiles.format", "json")
    .option("rescuedDataColumn", "_rescued_data")  # ciò che non rispetta lo schema
    .schema(SCHEMA)
    .load(SOURCE)
    .select(
        "*",
        F.col("_metadata.file_path").alias("_source_file"),
        F.current_timestamp().alias("_ingested_at"),
    )
)

query = (
    raw.writeStream.option("checkpointLocation", CHECKPOINT)
    .trigger(availableNow=True)  # processa i file nuovi e si ferma
    .toTable(TABLE)
)
query.awaitTermination()
