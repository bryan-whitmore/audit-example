<p align="center">
  <img src="assets/hero.jpg" alt="Two astronauts in VAST Data audit team suits reviewing a system audit overview on a holographic display, in a station module lined with storage racks" width="100%">
</p>

<h1 align="center">audit-example</h1>

<p align="center">
  Query the VAST Database audit log from Python, with Arrow and DuckDB examples.
</p>

---

Every S3, NFS and SMB operation a VAST cluster serves lands in an audit log
table in the database. These two examples read the S3 records out of it. One
returns an Arrow table. The other aggregates the same stream in DuckDB to show
which buckets took the most traffic and which objects were read most often.

## Setup

```bash
python3 -m venv .venv
.venv/bin/pip install -r requirements.txt
cp .env.example .env
```

Fill in `.env` with your endpoint and an S3 key pair. `.gitignore` excludes
`.env`, so credentials stay out of the repo.

```ini
VASTDB_ENDPOINT=http://10.0.0.1:80
VASTDB_ACCESS_KEY_ID=YOUR_ACCESS_KEY_ID
VASTDB_SECRET_ACCESS_KEY=YOUR_SECRET_ACCESS_KEY
VASTDB_DATA_ENDPOINTS=http://10.0.0.1:80,http://10.0.0.2:80,http://10.0.0.3:80
```

An exported shell variable beats the matching line in `.env`. That is normal
dotenv precedence, and it is easy to forget when you work against more than one
cluster. Both scripts print the endpoint, the key prefix and the data endpoints
to stderr before they connect, so check that banner when results look wrong.

`VASTDB_DATA_ENDPOINTS` is optional. List the CNode VIPs in the pool to spread
query data traffic across them. Leave it unset and every split goes through
`VASTDB_ENDPOINT`.

## Run

```bash
.venv/bin/python audit_query.py
.venv/bin/python audit_duck_query.py
```

`audit_query.py` selects `s3_bucket_name`, `name` and `rpc_type` where
`protocol = 'S3'` and prints the Arrow table.

`audit_duck_query.py` runs two aggregates over the same columns: operation
count per bucket, and the 15 most-read objects with their GET and PUT counts.

```
          s3_bucket_name  operation_count
0           example-db-1           456465
1     synthetic-datasets             1443
2          example-sales              305
```

## Reaching the table

Use `tx.audit_log()`. The bucket, schema and table names are constants in the
SDK, so there is nothing to configure and nothing to pass.

```python
with session.transaction() as tx:
    reader = tx.audit_log().select(columns=["s3_bucket_name", "name", "rpc_type"])
```

`tx.bucket("vast-audit-log-bucket")` does not work. The SDK sends a HEAD
request first, the cluster answers 404 for the audit log bucket, and the call
raises `MissingBucket` even for an identity with full read access.

`TableMetadata` does not work either. Loading it issues a `?sorted-columns`
request, which returns `InvalidArgument: Can't list sorted columns for Catalog
or Audit log bucket`. Call `tx.audit_log()` inside each transaction instead.
The call is cheap, since it builds the table reference without a round trip.

A predicated select triggers the same `?sorted-columns` request, and the SDK
logs the refusal as `RPC failed` even though the query returns correctly.
[audit_config.py](audit_config.py) installs a log filter that drops that one
message and lets every other RPC failure through.

Pass `fail_if_missing=False` to get `None` rather than an exception when the
cluster exposes no audit log. [audit_session.py](audit_session.py) turns that
into a message naming the two things to check.

## How it works

The `protocol = 'S3'` predicate is an ibis expression. VAST evaluates it on the
cluster, so non-S3 records never cross the wire. On the test cluster that cut
484,041 rows to 458,664. Column projection narrows each row to three fields.

`name` and `path` are structs, not strings:

```
name: struct<name: string, phandle: struct<clone_id: int32, handle_id: int64>>
```

The object name is `name.name`. DuckDB reads the Arrow stream through a
replacement scan: the SQL names `batches`, and DuckDB resolves that against the
local Python variable of the same name. A stream is consumed once, so each
query opens a fresh transaction and a fresh reader.

## Access requirements

Audit logging must be enabled on the cluster, and the querying identity must
appear in the cluster's audit-log reader list. An S3 policy granting read on
the bucket is not enough on its own.

## Tests

```bash
.venv/bin/pytest
```

The tests cover the configuration parsing only. Queries against a live cluster
are not unit tested: a mocked `vastdb` session would assert your own arguments
back at you, not the server's behavior. Both scripts were run end to end
against a VAST 5.4.6 cluster with `vastdb` 2.3.0.

## License

The code is [MIT](LICENSE) licensed.

The artwork in [assets/](assets/) is AI-generated and is not covered by that
grant. VAST Data names and logos belong to VAST Data.
