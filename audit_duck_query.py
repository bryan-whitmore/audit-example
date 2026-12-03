#!/usr/bin/env python3
"""Aggregate VAST audit records with DuckDB over the Arrow stream.

The VAST predicate pushes `protocol = 'S3'` to the cluster. DuckDB does the
grouping locally, so only the selected columns cross the wire.

Usage:
    python audit_duck_query.py
"""

import duckdb
from ibis import _

from audit_config import load_config
from audit_session import AUDIT_COLUMNS, build_query_config, open_audit_table

OPERATIONS_PER_BUCKET = """
SELECT s3_bucket_name
    ,count(*) AS operation_count
FROM batches
GROUP BY 1
ORDER BY 2 DESC
"""

BUSIEST_OBJECTS = """
WITH object_counts AS (
    SELECT s3_bucket_name
        ,name.name AS object_name
        ,SUM(CASE WHEN rpc_type = 'GET_OBJECT' THEN 1 ELSE 0 END) AS count_get_object
        ,SUM(CASE WHEN rpc_type = 'PUT_OBJECT' THEN 1 ELSE 0 END) AS count_put_object
    FROM batches
    GROUP BY 1,2
)
SELECT s3_bucket_name || '/' || object_name AS object_path
    ,count_get_object
    ,count_put_object
FROM object_counts
WHERE count_get_object > 0
ORDER BY 2 DESC
LIMIT 15
"""


def main() -> None:
    config = load_config()
    cfg = build_query_config(config)
    session, table_md = open_audit_table(config)
    conn = duckdb.connect()

    # DuckDB consumes the Arrow stream once, so each query opens its own
    # transaction and its own reader. The local name `batches` is what the
    # replacement scan in the SQL resolves against.
    for sql in (OPERATIONS_PER_BUCKET, BUSIEST_OBJECTS):
        with session.transaction() as tx:
            table = tx.table_from_metadata(table_md)
            batches = table.select(  # noqa: F841 - read by DuckDB replacement scan
                columns=AUDIT_COLUMNS,
                predicate=(_.protocol == "S3"),
                config=cfg,
            )
            print(conn.execute(sql).fetchdf())
            print()


if __name__ == "__main__":
    main()
