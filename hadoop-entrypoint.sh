#!/bin/bash
set -e

HADOOP_CONF=/opt/hadoop/etc/hadoop

cat > "$HADOOP_CONF/core-site.xml" << 'XML'
<?xml version="1.0" encoding="UTF-8"?>
<configuration>
  <property>
    <name>fs.defaultFS</name>
    <value>hdfs://namenode:8020</value>
  </property>
</configuration>
XML

cat > "$HADOOP_CONF/hdfs-site.xml" << 'XML'
<?xml version="1.0" encoding="UTF-8"?>
<configuration>
  <property>
    <name>dfs.replication</name>
    <value>1</value>
  </property>
  <property>
    <name>dfs.permissions.enabled</name>
    <value>false</value>
  </property>
  <property>
    <name>dfs.namenode.datanode.registration.ip-hostname-check</name>
    <value>false</value>
  </property>
</configuration>
XML

exec /opt/hadoop/bin/hdfs "$@"
