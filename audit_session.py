#!/usr/bin/env python3
"""Shared session and table-metadata setup for the audit log examples."""

import vastdb
from vastdb.config import QueryConfig
from vastdb.table import TableRef
from vastdb.table_metadata import TableMetadata

from audit_config import AuditConfig

# Columns both examples read. `name` is a struct; DuckDB reaches it as name.name.
AUDIT_COLUMNS = ["s3_bucket_name", "name", "rpc_type"]


def build_query_config(config: AuditConfig) -> QueryConfig:
    """Return a QueryConfig pinned to the configured CNode VIPs.

    Args:
        config: Loaded audit configuration.

    Returns:
        A QueryConfig with data_endpoints set when VIPs are configured.
    """
    cfg = QueryConfig()
    if config.data_endpoints:
        cfg.data_endpoints = list(config.data_endpoints)
    return cfg


def open_audit_table(config: AuditConfig):
    """Connect to the cluster and load the audit table's schema and stats.

    The metadata loads once in its own transaction, then serves every later
    transaction without a second round trip.

    Args:
        config: Loaded audit configuration.

    Returns:
        A (session, table_metadata) pair.
    """
    session = vastdb.connect(
        endpoint=config.endpoint,
        access=config.access_key,
        secret=config.secret_key,
    )

    table_md = TableMetadata(TableRef(config.bucket, config.schema, config.table))
    with session.transaction() as tx:
        table_md.load(tx)

    return session, table_md
