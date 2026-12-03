#!/usr/bin/env python3
"""Environment-driven configuration for the VAST audit log examples."""

import logging
import os
import warnings
from dataclasses import dataclass

from dotenv import load_dotenv

# The ADBC layer warns on every connect; these examples use the tabular RPC path.
warnings.filterwarnings("ignore", message="Cannot disable autocommit")

# A predicated select on the audit log asks the cluster for its sorted columns.
# The cluster refuses that request for the audit log bucket and the SDK logs the
# refusal, but the query still runs. Drop this one message and nothing else, so
# a genuine RPC failure still reaches the log.
SORTED_COLUMNS_NOISE = "Can't list sorted columns"


def _drop_sorted_columns_warning(record: logging.LogRecord) -> bool:
    """Return False for the expected sorted-columns refusal.

    Args:
        record: A log record from `vastdb.errors`.

    Returns:
        False to suppress the record, True to let it through.
    """
    return SORTED_COLUMNS_NOISE not in record.getMessage()


logging.getLogger("vastdb.errors").addFilter(_drop_sorted_columns_warning)

REQUIRED = ("VASTDB_ENDPOINT", "VASTDB_ACCESS_KEY_ID", "VASTDB_SECRET_ACCESS_KEY")


@dataclass(frozen=True)
class AuditConfig:
    """Connection settings for reading the audit log.

    Attributes:
        endpoint: VAST Database endpoint used for the transaction.
        access_key: S3 access key ID.
        secret_key: S3 secret access key.
        data_endpoints: CNode VIPs that carry query data traffic.
    """

    endpoint: str
    access_key: str
    secret_key: str
    data_endpoints: tuple[str, ...]


def parse_data_endpoints(raw: str | None) -> tuple[str, ...]:
    """Split a comma-separated endpoint list, dropping blanks.

    Args:
        raw: Raw `VASTDB_DATA_ENDPOINTS` value, or None when unset.

    Returns:
        Endpoint URLs in declaration order.
    """
    if not raw:
        return ()
    return tuple(part.strip() for part in raw.split(",") if part.strip())


def load_config(env_file: str = ".env") -> AuditConfig:
    """Read configuration from the environment, falling back to `.env`.

    Args:
        env_file: Path to a dotenv file. Existing environment variables win.

    Returns:
        A populated AuditConfig.

    Raises:
        SystemExit: A required variable is missing or empty.
    """
    load_dotenv(env_file)

    missing = [name for name in REQUIRED if not os.environ.get(name)]
    if missing:
        raise SystemExit(
            f"Missing required environment variable(s): {', '.join(missing)}. "
            f"Copy .env.example to .env and fill it in."
        )

    return AuditConfig(
        endpoint=os.environ["VASTDB_ENDPOINT"],
        access_key=os.environ["VASTDB_ACCESS_KEY_ID"],
        secret_key=os.environ["VASTDB_SECRET_ACCESS_KEY"],
        data_endpoints=parse_data_endpoints(os.environ.get("VASTDB_DATA_ENDPOINTS")),
    )


def describe(config: AuditConfig) -> str:
    """Render the configuration for display with the secret withheld."""
    endpoints = ", ".join(config.data_endpoints) or "(none, using endpoint)"
    return (
        f"endpoint:       {config.endpoint}\n"
        f"access key:     {config.access_key[:4]}...\n"
        f"secret key:     (set)\n"
        f"data endpoints: {endpoints}"
    )
