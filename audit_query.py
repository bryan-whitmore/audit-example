#!/usr/bin/env python3
"""Read S3 audit records from the VAST Database audit log into Arrow.

Usage:
    python audit_query.py
"""

from ibis import _

from audit_config import load_config
from audit_session import AUDIT_COLUMNS, build_query_config, open_audit_table


def main() -> None:
    config = load_config()
    cfg = build_query_config(config)
    session, table_md = open_audit_table(config)

    with session.transaction() as tx:
        table = tx.table_from_metadata(table_md)
        reader = table.select(
            columns=AUDIT_COLUMNS,
            predicate=(_.protocol == "S3"),
            config=cfg,
        )
        print(reader.read_all())


if __name__ == "__main__":
    main()
