# Iceberg Smoketest Environment

Local Iceberg integration environment for testing Java services before deployment.

| Component | Image | Purpose |
|-----------|-------|---------|
| **Nessie** | `ghcr.io/projectnessie/nessie:0.107.2` | REST catalog with Git-like versioning |
| **HDFS namenode** | `docker.io/apache/hadoop:3` | Prod-like distributed storage |
| **HDFS datanode** | `docker.io/apache/hadoop:3` | |
| **Spark** | `docker.io/apache/spark:3.5.1` | Engine wired with Iceberg + Nessie extensions |

## Quick start

```bash
# 1. Pull images explicitly — required if your container runtime has a custom
#    default registry configured (e.g. a corporate registry).
#    podman compose does not honour fully-qualified image names in compose files.
task setup

# 2. Start all services
task start

# 3. Run the smoketest (writes + reads back an Iceberg table via Nessie + HDFS)
task test

# 4. Stop when done (volumes are preserved)
task stop

# 5. Full teardown including volumes
task remove
```

By default tasks use `podman`. Override with `CONTAINER_CLI=docker task <task>`.

## Exploring the environment

### Nessie Web UI

Open http://localhost:19120 in a browser. You can browse branches, commits, and
tables that have been created through the catalog.

### Nessie REST API

```bash
# List branches
curl http://localhost:19120/api/v2/trees

# List tables on main branch
curl http://localhost:19120/api/v2/trees/main/entries
```

### HDFS NameNode UI

Open http://localhost:9870 to browse the filesystem, check datanode health,
and inspect what Iceberg has written under `/warehouse`.

### HDFS via CLI

```bash
# Open a shell on the namenode
podman compose exec namenode bash

# Then inside:
hdfs dfs -ls /warehouse
hdfs dfs -ls /warehouse/smokedb/occurrence
```

### Spark SQL shell

```bash
podman compose exec spark /opt/spark/bin/spark-sql

# Then inside spark-sql:
USE nessie.smokedb;
SHOW TABLES;
SELECT * FROM occurrence;
SELECT * FROM occurrence.snapshots;   -- Iceberg snapshot history
SELECT * FROM occurrence.history;     -- full history with timestamps
DESCRIBE EXTENDED occurrence;
```

### Spark shell (Scala)

```bash
podman compose exec spark /opt/spark/bin/spark-shell

// Then inside:
val df = spark.table("nessie.smokedb.occurrence")
df.show()
df.printSchema()
```

## Pointing your Java service at this environment

| Endpoint | Value |
|----------|-------|
| Nessie REST | `http://localhost:19120/api/v2` |
| HDFS | `hdfs://localhost:8020` |
| Warehouse path | `hdfs://localhost:8020/warehouse` |

> Inside the compose network use hostnames `nessie` and `namenode`.
> From your host or a Java service running outside compose use `localhost`.

Typical Iceberg Java API config:

```java
Map<String, String> props = Map.of(
    "catalog-impl",          "org.apache.iceberg.nessie.NessieCatalog",
    "uri",                   "http://localhost:19120/api/v2",
    "ref",                   "main",
    "authentication.type",   "NONE",
    "warehouse",             "hdfs://localhost:8020/warehouse"
);
CatalogUtil.loadCatalog("org.apache.iceberg.nessie.NessieCatalog", "nessie", props, hadoopConf);
```

## Notes

- Nessie uses **in-memory store** — catalog state is lost on container restart.
  Swap `NESSIE_VERSION_STORE_TYPE=ROCKSDB` and add a volume for persistence.
- HDFS replication is set to **1** — correct for a single datanode.
- Spark resolves `iceberg-spark-runtime` and `nessie-spark-extensions` from Maven
  Central on the first `task test`. They are cached inside the container and are
  gone on `task remove`.

## Troubleshooting

### hadoop-config/ files must be files, not directories

If you ever tried running this before the current setup was finalized, Podman may
have created `hadoop-config/core-site.xml` or `hadoop-config/hdfs-site.xml` as
**directories** instead of files (a side effect of failed bind-mount attempts).
The image build will silently succeed but the config won't be copied in.

Check before running `task setup`:

```bash
file hadoop-config/core-site.xml hadoop-config/hdfs-site.xml
# Should say: XML 1.0 document text
# If it says: directory — fix it:
rm -rf hadoop-config/core-site.xml hadoop-config/hdfs-site.xml
git checkout hadoop-config/core-site.xml hadoop-config/hdfs-site.xml
```

### Verify the image has the right config

```bash
podman run --rm --platform linux/amd64 iceberg-smoketest-hadoop:local \
  cat /opt/hadoop/etc/hadoop/core-site.xml
# Should show hdfs://namenode:8020
```

### Nessie or Spark not reachable

Give HDFS ~15 seconds after `task start` before running `task test` — the
namenode formats on first boot which takes a moment.