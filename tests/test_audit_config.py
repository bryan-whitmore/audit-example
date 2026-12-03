"""Unit tests for the pure configuration logic."""

import pytest

from audit_config import describe, load_config, parse_data_endpoints

CREDENTIALS = {
    "VASTDB_ENDPOINT": "http://vip-pool-host:80",
    "VASTDB_ACCESS_KEY_ID": "EXAMPLEKEYID",
    "VASTDB_SECRET_ACCESS_KEY": "example-secret-value",
}


@pytest.fixture(autouse=True)
def clear_env(monkeypatch):
    for name in (
        *CREDENTIALS,
        "VASTDB_BUCKET",
        "VASTDB_SCHEMA",
        "VASTDB_TABLE",
        "VASTDB_DATA_ENDPOINTS",
    ):
        monkeypatch.delenv(name, raising=False)


def set_credentials(monkeypatch):
    for name, value in CREDENTIALS.items():
        monkeypatch.setenv(name, value)


def test_unset_data_endpoints_yields_empty_tuple():
    assert parse_data_endpoints(None) == ()
    assert parse_data_endpoints("") == ()


def test_data_endpoints_split_on_comma_and_strip_whitespace():
    raw = "http://host-1:80, http://host-2:80 ,http://host-3:80"
    assert parse_data_endpoints(raw) == (
        "http://host-1:80",
        "http://host-2:80",
        "http://host-3:80",
    )


def test_trailing_comma_does_not_produce_an_empty_endpoint():
    assert parse_data_endpoints("http://host-1:80,") == ("http://host-1:80",)


def test_missing_credentials_exit_with_the_variable_names(monkeypatch):
    monkeypatch.setenv("VASTDB_ENDPOINT", CREDENTIALS["VASTDB_ENDPOINT"])
    with pytest.raises(SystemExit) as excinfo:
        load_config(env_file="/nonexistent")
    message = str(excinfo.value)
    assert "VASTDB_ACCESS_KEY_ID" in message
    assert "VASTDB_SECRET_ACCESS_KEY" in message
    assert "VASTDB_ENDPOINT" not in message


def test_table_location_defaults_to_the_cluster_audit_log(monkeypatch):
    set_credentials(monkeypatch)
    config = load_config(env_file="/nonexistent")
    assert config.bucket == "vast-audit-log-bucket"
    assert config.schema == "vast_audit_log_schema"
    assert config.table == "vast_audit_log_table"
    assert config.data_endpoints == ()


def test_environment_overrides_the_table_location(monkeypatch):
    set_credentials(monkeypatch)
    monkeypatch.setenv("VASTDB_BUCKET", "tenant-audit")
    monkeypatch.setenv("VASTDB_TABLE", "events")
    config = load_config(env_file="/nonexistent")
    assert config.bucket == "tenant-audit"
    assert config.table == "events"
    assert config.schema == "vast_audit_log_schema"


def test_describe_withholds_the_secret(monkeypatch):
    set_credentials(monkeypatch)
    rendered = describe(load_config(env_file="/nonexistent"))
    assert CREDENTIALS["VASTDB_SECRET_ACCESS_KEY"] not in rendered
    assert "EXAM" in rendered
    assert "EXAMPLEKEYID" not in rendered
