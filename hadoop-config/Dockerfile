FROM docker.io/apache/hadoop:3

USER root

# Copy to directory (trailing slash) so existing files get overwritten
COPY core-site.xml hdfs-site.xml /opt/hadoop/etc/hadoop/
