"""Unit tests for the pure parts of the session helpers."""

import pytest

from audit_config import AuditConfig
from audit_session import AUDIT_COLUMNS, audit_table, build_query_config


def make_config(data_endpoints=()):
    return AuditConfig(
        endpoint="http://vip-pool-host:80",
        access_key="EXAMPLEKEYID",
        secret_key="example-secret-value",
        data_endpoints=data_endpoints,
    )


class FakeTransaction:
    """Stands in for a transaction, returning whatever audit_log() should."""

    def __init__(self, table):
        self.table = table
        self.fail_if_missing = None

    def audit_log(self, fail_if_missing=True):
        self.fail_if_missing = fail_if_missing
        return self.table


def test_no_vips_leaves_data_endpoints_unset():
    cfg = build_query_config(make_config())
    assert not getattr(cfg, "data_endpoints", None)


def test_vips_reach_the_query_config_in_order():
    cfg = build_query_config(make_config(("http://host-1:80", "http://host-2:80")))
    assert cfg.data_endpoints == ["http://host-1:80", "http://host-2:80"]


def test_audit_table_returns_the_table_without_raising():
    tx = FakeTransaction(table="audit-log-table")
    assert audit_table(tx) == "audit-log-table"
    # A None return is handled here, so the SDK must not raise first.
    assert tx.fail_if_missing is False


def test_missing_audit_log_exits_with_both_things_to_check():
    with pytest.raises(SystemExit) as excinfo:
        audit_table(FakeTransaction(table=None))
    message = str(excinfo.value)
    assert "Enable audit logging" in message
    assert "reader list" in message


def test_audit_columns_match_the_duckdb_queries():
    # name is a struct; the SQL reaches the object name at name.name.
    assert AUDIT_COLUMNS == ["s3_bucket_name", "name", "rpc_type"]
