#!/usr/bin/env python3
"""Shared session and table setup for the audit log examples."""

import vastdb
from vastdb.config import QueryConfig
from vastdb.table import Table
from vastdb.transaction import Transaction

from audit_config import AuditConfig

# Columns both examples read. `name` is a struct; reach the object name at name.name.
AUDIT_COLUMNS = ["s3_bucket_name", "name", "rpc_type"]

MISSING_AUDIT_LOG = (
    "The audit log table is not present on this cluster. Enable audit logging, "
    "then add this identity to the audit-log reader list on the cluster."
)


def connect(config: AuditConfig):
    """Open a VAST Database session.

    Args:
        config: Loaded audit configuration.

    Returns:
        A connected vastdb session.
    """
    return vastdb.connect(
        endpoint=config.endpoint,
        access=config.access_key,
        secret=config.secret_key,
    )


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


def audit_table(tx: Transaction) -> Table:
    """Return the audit log table for an open transaction.

    The bucket, schema and table names are fixed by the SDK, so there is
    nothing to configure. `tx.bucket()` cannot reach this table: a HEAD against
    the audit log bucket returns 404 and the SDK raises MissingBucket.

    Args:
        tx: An open transaction.

    Returns:
        The audit log table.

    Raises:
        SystemExit: The cluster exposes no audit log table to this identity.
    """
    table = tx.audit_log(fail_if_missing=False)
    if table is None:
        raise SystemExit(MISSING_AUDIT_LOG)
    return table
