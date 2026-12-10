# db-semantic-mcp full reference

[Back to README](../README.en.md) · [繁體中文](reference.md) · [Manual setup](setup.en.md)

| I need to | Jump to |
|---|---|
| Check supported versions, install a wheel, or use the wizard | [Compatibility](#compatibility) · [Install details](#install-details) · [Setup and fixed profiles](#setup-and-fixed-profiles) |
| Configure where queries can read | [SQL Server databases](#multiple-sql-server-databases-in-one-mcp) · [Oracle sources](#oracle-connection-and-source-rules) |
| Check execution, results, or cache behavior | [SQL execution and limits](#sql-execution-and-limits) · [Tools, cache and diagnostics](#tools-cache-and-diagnostics) |
| Upgrade or verify an installation | [Migration](#migrate-an-older-sql-server-installation) · [Develop and validate](#develop-and-validate) · [Validation records](#validation-records) |

## Compatibility

Compatibility targets: SQL Server 2017+, Oracle 19c+, Python 3.11+. The actual live matrix uses SQL Server 2022 and Oracle 23.26.3, with Oracle Thin/Thick and TCP/TCPS. Exact Oracle 19c and LDAP current-user links have not been live certified.

## Install details

Build a local wheel:

```bash
uv build
uv tool install --reinstall './dist/lukestack_db_semantic_mcp-0.8.1-py3-none-any.whl[oracle]'
```

Thin is the default and needs no Oracle Client. Thick requires matching official Oracle Client libraries, explicit `driver_mode: "thick"`, and `client_lib_dir` when needed. Mode is process-wide: use a fresh MCP process for each mode. See [official driver installation](https://python-oracledb.readthedocs.io/en/stable/user_guide/installation.html) and [initialization](https://python-oracledb.readthedocs.io/en/stable/user_guide/initialization.html).

## Setup and fixed profiles

```bash
db-semantic-mcp setup
# Optional smaller tool surface
db-semantic-mcp setup --tool-profile explore
```

### Wizard controls and client locations

- Use Up/Down and Enter, and press Space to select one or more clients. Passwords are masked. Ctrl+C cancels. Set `NO_COLOR=1` to disable colors.
- Choose read-only or limited writes and confirm the summary. Oracle prompts cover Thin/Thick, service/SID/TNS, TLS, and explicitly authorized existing DB links. The wizard checks metadata and the MCP handshake and backs up client files. Write permissions are outside this check.
- In interactive setup, select a scope for each client. With flags, use `--scope project|global`. The default is project. Repeat `--client` to select several clients. `--client-config` requires one client.

| Client | Project | Global |
|---|---|---|
| Codex | `.codex/config.toml` in a trusted project | `~/.codex/config.toml` |
| Claude Code | `.mcp.json` | `~/.claude.json` |
| Cursor | `.cursor/mcp.json` | `~/.cursor/mcp.json` |
| Claude Desktop | — | Client settings |
| Hermes Agent | — | `~/.hermes/config.yaml` or `$HERMES_HOME/config.yaml` |

Reload MCP after setup. Hermes keeps existing YAML comments and reloads with `/reload-mcp`. For an environment credential, add the variable to the entry's `env`.

### Profile isolation and diagnostics

Each connection gets a separate process, credential reference, policy and cache. Use distinct names such as `erp_prod`, `oracle_test` and `reporting`. Ask the agent to use the corresponding MCP server. Profiles ignore inherited `SEMANTIC_MCP_*` values and cwd `.env`.

Execution recording is off by default. Set `execution_recording_enabled` to `true` in `connection.json`, or accept the setup prompt, then restart that MCP process. Rows go into that connection's SQLite cache. Query details are in [execution recording validation](validation-execution-recording.md). The log stores full SQL and parameters and does not add fields to MCP tool responses.

For sample profiles, client registration, and environment variables, see [manual setup](setup.en.md). A profile's `readonly`, policy profile name, and allowed operations must agree.

```bash
db-semantic-mcp serve --config /absolute/private/connection.json
db-semantic-mcp doctor --config /absolute/private/connection.json
```

Client entries use the installed Python executable with `-I -m db_semantic_mcp.main serve --config ABSOLUTE_PATH`. Moving that environment requires reinstall/setup. Doctor reports SQL Server database/visible-table count, or Oracle server version, driver mode, actual local transport, configured source availability and full capabilities. Both include the MCP tool count; neither reports the driver package version. It never probes write permission by modifying data.

Default profile roots:

| Platform | Root |
|---|---|
| macOS | `~/Library/Application Support/db-semantic-mcp/connections/` |
| Windows | `%APPDATA%\db-semantic-mcp\connections\` |
| Linux | `$XDG_CONFIG_HOME/db-semantic-mcp/connections/`, default `~/.config/db-semantic-mcp/connections/` |

Passwords use the system keyring. On macOS/Linux, explicit consent can enable a private plaintext fallback (directory `0700`, file `0600`). Windows uses keyring. Environment credential references are available for manual profiles. Existing environment startup remains available; see [.env.example](../.env.example).

## Multiple SQL Server databases in one MCP

The interactive installer can register one MCP entry for several databases on the same SQL Server using one login. Select databases with Space, then select the bootstrap database. Discovery lists visible, connectable non-system databases; a manual-name option is available. v3 needs `VIEW DEFINITION` and `ALTER ANY SECURITY POLICY` on each database plus actual data permissions, to prove catalog visibility including security policies hidden by object-level DENY. The latter is a powerful permission; setup never grants it automatically, and refuses incomplete metadata visibility. An administrator must evaluate an appropriate login.

Use the v3 [connection example](../config/connection.sqlserver.multi.example.json) and matching [policy](../config/policy.sqlserver.multi.example.json). Save them as private `connection.json` and `policy.json`, set the password environment reference, and run `serve --config /absolute/path/connection.json`. Existing v2 single-database and Oracle configurations remain supported.

```text
list_databases()
get_tables(database="ERP")
plan_or_execute_query(database="ERP", query="SELECT o.OrderId, c.CustomerName FROM ERP.dbo.Orders o JOIN CRM.sales.Customers c ON o.CustomerId=c.CustomerId")
```

Multi-database requests must specify `database`; the profile's bootstrap database is not a request default. Every tool profile includes `list_databases` in v3. This offline tool lists only the configured and policy-authorized intersection. Global and per-database object scopes both apply. Native cross-database SELECT uses three-part names; the executing connection verifies every source and supported view/synonym chain. Unproven metadata, unauthorized databases, linked servers and cross-database writes are refused. Computed/custom-type/external/RLS-backed sources without safe evidence are refused. v3 writes require a direct physical table in the starting database. Targets with triggers, defaults, checks, foreign keys, bound rules or temporal behavior are conservatively refused until their implicit work can be proved; writes through views or synonyms are also refused. Caller SQL is never rewritten and collation conflicts are not automatically corrected.

Each request binds its own database, policy snapshot and cache namespace. Metrics and optional execution recording belong to that database; a cross-database query is recorded once under its starting database. Authorized query responses include `referenced_databases`. Relationship discovery remains local to the selected database.

Resources accept `?database=ERP`, for example `semantic://summary/database?database=ERP`. `doctor --config PATH` checks each authorized database; add `--database ERP` to check one. Failures return a nonzero exit status. Other databases initialize lazily; one unavailable non-bootstrap database does not terminate the MCP service.

## Oracle connection and source rules

Choose exactly one `oracle.service_name`, `oracle.sid` or `oracle.dsn`. Service/SID also require `server` and `port`. TNS aliases require a suitable `config_dir`; never embed credentials in DSN. `database` identifies the connection/cache, while the Oracle option selects its service or SID.

For direct connections, `encrypt=false` means TCP and `encrypt=true` means TCPS. Specify the correct listener port explicitly. Thin TCPS uses `wallet_location` and an optional `wallet_password_env` reference. Thick trust lives in `sqlnet.ora` under `config_dir`. Server DN matching is mandatory; `ssl_server_cert_dn` optionally fixes the expected DN. DSN/TNS addresses must all match `encrypt`; mixed protocols and downgrade attempts fail. Doctor verifies the actual local `NETWORK_PROTOCOL`. DB link transport is database-managed and is not certified as end-to-end TLS.

`connection.json.sources` defines routes, **not authorization**. An Oracle remote needs a matching `policy.scope.sources` grant with allowed schemas and operations. Unlisted links fail closed. A readonly route cannot write even if policy allows it. The product uses existing links; it never creates links or grants.

Exploration tools accept optional `source`, default `local`. For example, `get_tables(source="remote")` discovers that source through the base login. `plan_or_execute_query` accepts caller SQL and does not add links or translate dialects:

```sql
SELECT AMOUNT FROM DBMCP_TEST.DBMCP_ORDERS@DBMCP.REMOTE.TEST;
SELECT AMOUNT FROM DBMCP_TEST.DBMCP_REMOTE_CHAIN;
```

Use an explicit remote owner when the current schema cannot be proved. Private/public and chained synonyms preserve their exposed name, resolution chain and canonical target. Every path and target must be authorized. Public synonyms can point to an authorized remote-only owner. Cycles, unknown links, unavailable routes and unproved targets are rejected. Every startup binds its cache namespace before cache-first lookup, including environment startup. Namespaces isolate provider, endpoint/service, principal, effective policy, driver options and source/route. The configured cache path remains the root; identical identities reuse a stable path, clones do not nest hashes, and policy reload selects a new namespace. Old cache files are retained. Each request retains one policy snapshot during concurrent reload.

Oracle inventory defaults to application schemas (`ORACLE_MAINTAINED=N`); explicit `allowed_schemas` can include system schemas. Catalog includes columns, precision/scale/length semantics, comments, PK, ordered compound FK, indexes, views, synonyms and static dependencies. PL/SQL PACKAGE/PACKAGE BODY/PROCEDURE/FUNCTION definitions are withheld even with unrestricted local scope. Authorized metadata/static dependencies remain available with IO completeness unknown. No complete dynamic SQL or PL/SQL control-flow analysis is claimed. VIEW definitions require strict reference/function/column proof; unproved MATERIALIZED VIEW definitions are withheld.

## SQL execution and limits

### Allowed statements

Both providers default to `SELECT`. Explicit limited writes allow a single `INSERT ... VALUES` or `UPDATE ... WHERE`. DELETE, DDL, procedure/PLSQL execution, transaction control, opaque sources and unsafe batches are refused. SQL Server scalar DECLARE/SET before one SELECT is supported within strict restrictions; Oracle uses native Oracle SQL. No dialect translation occurs. Oracle also rejects SELECT FOR UPDATE, sequences, remote/custom functions and unknown possibly side-effecting functions. Policies do not grant database permissions.

### Oracle source checks

Before parsing or executing caller SQL, Oracle requires same-session SYS catalog evidence to prove scalar physical columns and supported access paths. An entire target is refused if any column (including hidden columns) is a named type, virtual column or unknown type, or if it has VPD policies, external/object-table storage or domain/function-based/unknown indexes. This also applies through synonyms, views and remote links, even when the query projects only another safe column or uses `*`, filters, joins, grouping or sorting. Ordinary physical scalar tables and approved builtins remain supported. Views additionally require live definition/dependency proof. Materialized views require live `ON_QUERY_COMPUTATION=N`; Y, unknown or missing evidence is conservatively denied. This does not imply every direct real-time materialized-view SELECT invokes custom code. Missing catalog evidence fails closed; no PL/SQL expression parser or bypass is provided.

### Result and execution limits

| Limit | Default | Setting |
|---|---:|---|
| Returned rows | 1000 | `max_rows_returned`; per-call `max_rows` can lower it |
| JSON columns + retained rows | 65536 bytes | `max_response_bytes` |
| Cell text / binary hex | 2000 characters | `max_cell_chars` |
| List items | 500 | `max_list_items` / tool `limit` |
| Affected rows | 100 | `max_rows_affected` |
| Timeout | 30 seconds | `query_timeout` |

Cell truncation retains up to max_cell_chars content characters and adds a visible truncation marker. Response envelopes are additional to the row byte cap. Too-wide headers retain the truthful `executed` state and return `columns_omitted=true`, `truncated=true`, `result_complete=false` without an oversized column list. Check completeness flags even when execution succeeded. Truncation is flagged with its reason; retained `row_count` differs from `total_row_count`, which is null when the result was not exhausted. Narrow SQL with WHERE, fewer columns, TOP/FETCH or aggregates. Oracle LOB reads are bounded while the connection remains open; no full-read fallback. Remote LOB support depends on driver/server.

### Oracle precision and timeouts

Oracle NUMBER stays Decimal, never float. Thin accepts only proven TIMESTAMP precision 0..6; native higher/unknown precision, TZ and LTZ are rejected with an explicit `TO_CHAR` workaround. Thick preserves FF9 and timezone text; LTZ is rendered in UTC because its original zone is not stored. For explicit text, use `TO_CHAR(ts, 'YYYY-MM-DD HH24:MI:SS.FF9')` or `TO_CHAR(tz, 'YYYY-MM-DD HH24:MI:SS.FF9 TZR TZD')`. Thin LTZ text uses the login session timezone. SQLGlot analyzes the original SQL without rewriting it.

Oracle `query_timeout` is `call_timeout` per network round trip, not a total query deadline. `connect_timeout` is per-address TCP establishment, not a total login deadline. Cancelling/disconnecting an MCP caller does not interrupt a running synchronous driver; workers retain capacity until cleanup, and a write may finish after cancellation. Never assume cancellation means rollback.

### Write caps and transaction outcomes

Fixed profiles and every Oracle configuration always roll back affected-row cap breaches, including an Oracle caller requesting report mode. Non-fixed SQL Server environment/policy configurations use report behavior by default; enable `strict_rows_affected_cap` or `affected_rows_policy="strict"` for rollback. Autocommit is off. Unknown commit/rollback acknowledgement returns `transaction_state="unknown"`, `automatic_retry_allowed=false`; `executed=false` does not prove rollback. Verify outcome before manual retry after an unknown result, timeout or client cancellation. Distributed writes use the same rule; no forced transaction resolution or automatic retry.

### Schema validation and denials

`validate_result_schema=true` adds authorized SELECT metadata preflight; this is optional and does not prove business correctness. Oracle preflight never parses unproved DDL. Denials include structured rule/message/hint. Restricted definitions carry omission/completeness flags.

## Tools, cache and diagnostics

| Task | Tools |
|---|---|
| Browse metadata | `get_tables`, `describe_table`, `describe_object` |
| Explore relationships and dependencies | `get_table_relationships`, `get_dependency_chain`, `detect_lookup_tables`, `find_join_path`, `discover_relevant_tables` |
| Check policy or run SQL | `get_execution_policy`, `plan_or_execute_query` |
| Maintain the cache and inspect metrics | `refresh_schema_cache`, `tool_metrics` |

Tool profiles expose `all` (12), `query` (2), `explore` (8), or `maintenance` (3). Policy applies to every profile. Resources support `?source=CONFIGURED_ID`.

Responses include compact provider/source/database provenance and precision/driver flags. Call `get_execution_policy` for full capability descriptions, timeout semantics, inventory scope and temporal workarounds; doctor also includes full capabilities. No summary/sample/detail modes or token budgets are implemented. Version 2 JSON rejects the retired `budget` field; `migrate` removes it from version 1 profiles. Only unversioned in-process profile construction discards it for compatibility. Output is bounded and structuredContent/outputSchema validated.

Metadata, resources, dependencies and queries share scope. Compound FK ordering and identity are retained. Cardinality stays unknown without valid uniqueness evidence. Discovery uses local metadata and optional `discovery_aliases`, without external models. Cache snapshots include comments/constraints/index changes; default TTL is 300 seconds with single-flight background revalidation. Remote cache warmup is on demand. Offline cached content is explicitly stale. Snapshot identity refers to returned content, not a concurrent newer refresh. Default DB worker limit is 4. `tool_metrics` reports bytes, latency, worker waits and failure categories without storing SQL, rows or passwords.

## Migrate an older SQL Server installation

Old CLI/module aliases are removed. Preview first; preview reads no credential and writes nothing:

```bash
db-semantic-mcp migrate --legacy-root /absolute/old/connections --config-dir /absolute/new/connections --dry-run
db-semantic-mcp migrate --legacy-root /absolute/old/connections --config-dir /absolute/new/connections --apply
```

Optional `--client CLIENT --client-config PATH` or repeated `--client-path CLIENT=PATH` selects client files. Apply copies credentials to new references, preserves names/scope/stricter caps, creates v2 profiles and validates MCP. Only positively identified old-owned client entries are rewritten. Originals and backups remain; concurrent edits are preserved. Old cache is not migrated. Rebuild the cache against the new isolated profile.

## Develop and validate

```bash
uv sync --locked --extra dev --extra oracle
uv run pytest -q
uv run ruff check .
uv run ruff format --check .
uv lock --check
uv build
```

Live tests skip without explicit disposable opt-in. See [portable fixtures and commands](testing-oracle.md) and [actual release evidence](validation-0.8.0.md). Mock tests do not certify a database version.

## Local Docker demo

Create isolated SQL Server and Oracle databases with sample data and run actual MCP checks. An optional second Oracle exercises DB links; Thin and Thick share the same Oracle server. See the [local Docker guide](local-docker.md) for commands, private profiles, sample SQL, and explicit data cleanup.

## Validation records

| Record | What it covers |
|---|---|
| [Live test guide](testing-oracle.md) | Disposable profiles, read tests, and separate write opt-in |
| [0.8.0 evidence](validation-0.8.0.md) | Tested versions, Oracle driver and transport matrix, and wheel smoke tests |
| [SQL Server multi-database](validation-multi-database.md) | v3 routing, real-server checks, and test boundaries |
| [Execution recording](validation-execution-recording.md) | SQLite storage, retention, and measurement |
| [Design decisions](decisions/2026-10-15-db-semantic-mcp.md) | Historical SQL Server and Oracle trade-offs |
