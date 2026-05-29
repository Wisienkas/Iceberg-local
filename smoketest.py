#!/usr/bin/env python3
"""
Iceberg smoketest via Nessie catalog + HDFS storage.

Run inside the spark container:
  docker compose exec spark /opt/spark/bin/spark-submit /opt/smoketest.py
  podman compose exec spark /opt/spark/bin/spark-submit /opt/smoketest.py
"""

from pyspark.sql import SparkSession
from pyspark.sql.types import StructType, StructField, StringType, IntegerType

CATALOG = "nessie"
DB      = "smokedb"
TABLE   = f"{CATALOG}.{DB}.occurrence"

def main():
    spark = (
        SparkSession.builder
        .appName("iceberg-smoketest")
        # spark-defaults.conf is already mounted — no extra config needed here
        .getOrCreate()
    )
    spark.sparkContext.setLogLevel("WARN")

    print("\n=== Iceberg smoketest ===\n")

    # 1. Create namespace
    spark.sql(f"CREATE NAMESPACE IF NOT EXISTS {CATALOG}.{DB}")
    print(f"[OK] namespace {CATALOG}.{DB}")

    # 2. Create Iceberg table
    spark.sql(f"""
        CREATE TABLE IF NOT EXISTS {TABLE} (
            occurrenceId  STRING,
            species       STRING,
            count         INT
        )
        USING iceberg
        PARTITIONED BY (species)
    """)
    print(f"[OK] table {TABLE} created")

    # 3. Write some rows
    schema = StructType([
        StructField("occurrenceId", StringType()),
        StructField("species",      StringType()),
        StructField("count",        IntegerType()),
    ])
    rows = [
        ("occ-001", "Homo sapiens",     42),
        ("occ-002", "Panthera leo",      7),
        ("occ-003", "Homo sapiens",     13),
        ("occ-004", "Passer domesticus", 99),
    ]
    df = spark.createDataFrame(rows, schema)
    df.writeTo(TABLE).append()
    print(f"[OK] wrote {df.count()} rows")

    # 4. Read back
    result = spark.table(TABLE)
    total = result.count()
    print(f"[OK] read back {total} rows")
    result.show()

    assert total == len(rows), f"Expected {len(rows)} rows, got {total}"

    # 5. Check snapshot history (proves Iceberg versioning is working)
    history = spark.sql(f"SELECT * FROM {TABLE}.snapshots")
    snap_count = history.count()
    print(f"[OK] {snap_count} snapshot(s) in Iceberg history")
    history.show(truncate=False)

    # 6. Check Nessie catalog lists the table
    tables = spark.sql(f"SHOW TABLES IN {CATALOG}.{DB}")
    print(f"[OK] tables visible in Nessie catalog:")
    tables.show()

    print("\n=== smoketest PASSED ===\n")
    spark.stop()

if __name__ == "__main__":
    main()
