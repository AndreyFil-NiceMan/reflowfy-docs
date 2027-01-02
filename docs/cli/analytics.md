---
sidebar_position: 9
---

# reflowfy analytics

Create and check the ClickHouse tables that keep [run history](../operations/history.md).
Both commands read the same variables as the manager (`CLICKHOUSE_URL`, `CLICKHOUSE_USER`,
`CLICKHOUSE_PASSWORD`, `CLICKHOUSE_DATABASE`, `CLICKHOUSE_CLUSTER`, `CLICKHOUSE_CA_CERTS`,
`ANALYTICS_RETENTION_DAYS`).

## `reflowfy analytics init`

Creates the database and its tables, or brings them up to date. Safe to run again: it applies
only what is missing, and moves the tables' TTL when `ANALYTICS_RETENTION_DAYS` changed.

```bash
reflowfy analytics init
# ✓ Applied version(s) [1, 2]
reflowfy analytics init
# ✓ Schema up to date
```

`--print-sql` prints the statements instead, and connects to nothing: for a DBA who creates
the tables with their own tools.

## `reflowfy analytics status`

Checks the tables and exits 1 unless they are ready: every table there, each set to keep a
batch that is sent twice only once, and each retention shown (`!` when it is not
`ANALYTICS_RETENTION_DAYS`; `init` moves it). It also exits 1 when `CLICKHOUSE_URL` reaches servers that do
not hold the same rows ([several servers](../operations/history.md#clickhouse-with-several-servers)), and so does `init`.

`! could not check that CLICKHOUSE_URL reaches one shard (DatabaseError)` means that the check itself failed, with
the error named. It does not change the exit code. Check by hand that the address reaches one server, or the
replicas of one shard.

```bash
reflowfy analytics status
# ClickHouse 25.8.2.29, database reflowfy
# Schema versions applied: [1, 2]
# ✓ executions: kept 30 days
# ...
# ✓ Ready
```

## Exit codes

| Code | Meaning |
|---|---|
| `0` | done / ready |
| `1` | ClickHouse unreachable (the error type is printed), the tables are not ready, or `CLICKHOUSE_URL` reaches servers with different rows |
| `2` | settings that cannot work: no `CLICKHOUSE_URL`, or a variable that is not a number |
