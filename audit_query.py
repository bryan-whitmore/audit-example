#!/usr/bin/env python3
"""Read S3 audit records from the VAST Database audit log into Arrow.

Usage:
    python audit_query.py
"""

import sys

from ibis import _

from audit_config import describe, load_config
from audit_session import AUDIT_COLUMNS, audit_table, build_query_config, connect


def main() -> None:
    config = load_config()
    # Report the target on stderr. An exported VASTDB_* variable overrides
    # .env, so a run can otherwise reach a different cluster unannounced.
    print(describe(config), file=sys.stderr)
    cfg = build_query_config(config)
    session = connect(config)

    with session.transaction() as tx:
        reader = audit_table(tx).select(
            columns=AUDIT_COLUMNS,
            predicate=(_.protocol == "S3"),
            config=cfg,
        )
        print(reader.read_all())


if __name__ == "__main__":
    main()
