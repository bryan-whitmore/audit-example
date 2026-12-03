# audit-example

Query the VAST Database audit log from Python. Two examples read the same S3
audit records: one returns an Arrow table, the other aggregates them in DuckDB.

## Setup

```bash
python3 -m venv .venv
.venv/bin/pip install -r requirements.txt
cp .env.example .env
```

Fill in `.env` with your endpoint and an S3 key pair that can read the audit
log bucket. `.gitignore` excludes `.env`, so credentials stay out of the repo.

```ini
VASTDB_ENDPOINT=http://10.0.0.1:80
VASTDB_ACCESS_KEY_ID=YOUR_ACCESS_KEY_ID
VASTDB_SECRET_ACCESS_KEY=YOUR_SECRET_ACCESS_KEY
VASTDB_DATA_ENDPOINTS=http://10.0.0.1:80,http://10.0.0.2:80,http://10.0.0.3:80
```

`VASTDB_BUCKET`, `VASTDB_SCHEMA` and `VASTDB_TABLE` default to the names a VAST
cluster creates for its audit log. Set them only if yours differ.

`VASTDB_DATA_ENDPOINTS` is optional. List the CNode VIPs in the pool to spread
query data traffic across them. Leave it unset and every split goes through
`VASTDB_ENDPOINT`, which limits throughput to one CNode.

## Run

```bash
.venv/bin/python audit_query.py
.venv/bin/python audit_duck_query.py
```

`audit_query.py` selects `s3_bucket_name`, `name` and `rpc_type` where
`protocol = 'S3'` and prints the Arrow table.

`audit_duck_query.py` runs two aggregates over the same stream: operation count
per bucket, and the 15 most-read objects with their GET and PUT counts.

## How it works

The `protocol = 'S3'` predicate is an ibis expression. VAST pushes it down and
evaluates it on the cluster, so non-S3 records never cross the wire. Column
projection narrows each row to three fields.

`TableMetadata` loads the schema and statistics once, in its own transaction.
Later transactions call `tx.table_from_metadata()` and skip the round trip.

DuckDB reads the Arrow stream through a replacement scan: the SQL names
`batches`, and DuckDB resolves that against the local Python variable of the
same name. A stream is consumed once, so each query opens a fresh transaction
and a fresh reader.

## Audit log access

The cluster must have audit logging enabled, and the querying identity must
appear in the cluster's audit-log reader list. Without that entry the bucket
returns `MissingBucket` even though the key is valid.

## Tests

```bash
.venv/bin/pytest
```

The tests cover the configuration parsing only. Queries against a live cluster
are not unit tested: a mocked `vastdb` session would assert your own arguments
back at you, not the server's behavior.
