# Databricks notebook source
# Silver: tipi corretti, righe non valide scartate, nessun duplicato.
from delta.tables import DeltaTable
from pyspark.sql import DataFrame, SparkSession
from pyspark.sql import functions as F

spark = SparkSession.builder.getOrCreate()

SOURCE = "workspace.plant.bronze_readings"
TARGET = "workspace.plant.silver_readings"
CHECKPOINT = "/Volumes/workspace/plant/checkpoints/silver"

# COMMAND ----------

spark.sql(f"""
    CREATE TABLE IF NOT EXISTS {TARGET} (
        plant_id STRING,
        moisture INT,
        pump_on BOOLEAN,
        created_at TIMESTAMP
    )
""")

# COMMAND ----------


def clean(df: DataFrame) -> DataFrame:
    return (
        df.select(
            "plant_id",
            "moisture",
            "pump_on",
            F.col("created_at").cast("timestamp").alias("created_at"),
        )
        .dropna()
        .filter(F.col("moisture").between(0, 4095))
        .dropDuplicates(["plant_id", "created_at"])  # doppioni nello stesso batch
    )


def upsert(batch: DataFrame, batch_id: int) -> None:
    (
        DeltaTable.forName(batch.sparkSession, TARGET)
        .alias("t")
        .merge(
            clean(batch).alias("s"),
            "t.plant_id = s.plant_id AND t.created_at = s.created_at",
        )
        .whenNotMatchedInsertAll()  # doppioni di batch precedenti: ignorati
        .execute()
    )


# COMMAND ----------

query = (
    spark.readStream.table(SOURCE)  # solo le righe di Bronze non ancora lette
    .writeStream.foreachBatch(upsert)
    .option("checkpointLocation", CHECKPOINT)
    .trigger(availableNow=True)
    .start()
)
query.awaitTermination()
