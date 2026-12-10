# Manual setup and environment variables

[Back to README](../README.en.md) · [繁體中文](setup.md) · [Full reference](reference.en.md)

Use a fixed profile for automated setup, OpenCode, or another stdio client. Keep `connection.json` and `policy.json` together in a private directory.

[Configure a client](#manual-client-setup) · [Choose an environment mode](#environment-variables)

## Manual client setup

### 1. Copy the connection and policy examples

Save the copies as `connection.json` and `policy.json`.

| Scenario | connection.json example | policy.json example |
|---|---|---|
| SQL Server, one database | [connection.sqlserver.example.json](../config/connection.sqlserver.example.json) | [policy.example.json](../config/policy.example.json) |
| SQL Server, multiple databases | [connection.sqlserver.multi.example.json](../config/connection.sqlserver.multi.example.json) | [policy.sqlserver.multi.example.json](../config/policy.sqlserver.multi.example.json) |
| Oracle | [connection.oracle.example.json](../config/connection.oracle.example.json) | [policy.oracle.example.json](../config/policy.oracle.example.json) |

Edit `server`, `database` and `user` in `connection.json`. With `readonly: true`, keep `active_profile` set to `readonly` in `policy.json`.

### 2. Set the password variable

Set the variable named by `credential.key` in `connection.json`. The SQL Server example uses `DBMCP_SQL_PASSWORD`. Use the corresponding name from the selected profile. See [environment variables](#environment-variables).

### 3. Verify the profile

Continue when the output shows `"ok": true`.

```bash
db-semantic-mcp doctor --config /absolute/path/connection.json
```

### 4. Register with your client

Use the absolute command path from `command -v db-semantic-mcp`. This example registers a SQL Server profile in Claude Code.

```json
{
  "mcpServers": {
    "erp_prod": {
      "command": "/absolute/path/db-semantic-mcp",
      "args": ["serve", "--config", "/absolute/path/connection.json"],
      "env": { "DBMCP_SQL_PASSWORD": "${DBMCP_SQL_PASSWORD}" }
    }
  }
}
```

### Client config and credential forwarding

| Client | Config file | How to pass the password variable |
|---|---|---|
| Claude Code | `.mcp.json` | `"env": {"VAR": "${VAR}"}` |
| Codex | `[mcp_servers.NAME]` in `.codex/config.toml` | `env_vars = ["VAR"]` |
| OpenCode | `mcp.NAME` in `opencode.json`, with `type: "local"` and `command` as an array | `"environment": {"VAR": "{env:VAR}"}` |
| Hermes Agent | `~/.hermes/config.yaml` | List the variable in the entry's `env` |
| Cursor, Claude Desktop | Use the wizard instead | The wizard stores the password in the keyring, so no env is needed |

Config files hold variable references only. Never write a plaintext password into them.

## Environment variables

| Mode | How to tell | Variables read |
|---|---|---|
| Profile mode (recommended) | `serve --config` or `doctor --config` | Explicit credential or Oracle wallet password references |
| Env mode (single connection) | `serve` without `--config` | `SEMANTIC_MCP_*` plus `.env` in the working directory |

> **Fixed profile:** `serve --config` ignores `SEMANTIC_MCP_*` and the working directory’s `.env`. To change row limits, timeouts or the tool set, edit `connection.json` or `policy.json`.

### Profile mode: password variables

| Variable | When needed | Notes |
|---|---|---|
| Name set in `credential.key` | `credential.storage` is `env` | Your choice of name, letters, digits and underscores only. **The MCP process must see it.** Exporting it in your shell does not mean the client forwards it |
| Name set in `oracle.wallet_password_env` | Oracle Thin TCPS with a password-protected wallet | Same as above |

Profiles created by the wizard use the keyring or a private file and need no env.

### Env mode: `SEMANTIC_MCP_*`

The full list and scenario examples are in [.env.example](../.env.example).

**Connection (required)**

| Variable | Default | Notes |
|---|---|---|
| `SEMANTIC_MCP_DATABASE_TYPE` | `sqlserver` | `sqlserver` or `oracle` |
| `SEMANTIC_MCP_SERVER` | none | Host, IP, named instance or Azure FQDN |
| `SEMANTIC_MCP_DATABASE` | none | Required for SQL Server. Oracle falls back to the service/SID |
| `SEMANTIC_MCP_USER`, `SEMANTIC_MCP_PASSWORD` | none | Optional with SQL Server Windows authentication |
| `SEMANTIC_MCP_ORACLE` | none | Required for Oracle, JSON. Exactly one of `service_name`, `sid`, `dsn` |

**Connection (optional)**

| Variable | Default | Notes |
|---|---|---|
| `SEMANTIC_MCP_PORT` | `1433`/`1521` | By database type |
| `SEMANTIC_MCP_ENCRYPT` | `false` | `true` enables TLS. Automatic for Azure SQL |
| `SEMANTIC_MCP_WINDOWS_AUTH` | `false` | SQL Server on Windows only |
| `SEMANTIC_MCP_SOURCES` | none | Oracle DB link routes, JSON. The policy must also authorize them |

**Permissions and limits**

| Variable | Default | Notes |
|---|---|---|
| `SEMANTIC_MCP_POLICY_FILE` | built-in read-only | Path to a policy JSON file |
| `SEMANTIC_MCP_POLICY_PROFILE` | the file's `active_profile` | For example `read_write_safe` enables limited writes |
| `SEMANTIC_MCP_MAX_ROWS_RETURNED` | `1000` | SELECT row cap |
| `SEMANTIC_MCP_MAX_ROWS_AFFECTED` | `100` | Write affected-row cap |
| `SEMANTIC_MCP_QUERY_TIMEOUT` | `30` | Seconds |

**Tools and cache**

| Variable | Default | Notes |
|---|---|---|
| `SEMANTIC_MCP_TOOL_PROFILE` | `all` | `all` 12 tools, `explore` 8, `maintenance` 3, `query` 2 |
| `SEMANTIC_MCP_CACHE_PATH` | `./cache/semantic_mcp.db` | Use an absolute path when running several instances |
| `SEMANTIC_MCP_DISCOVERY_ALIASES` | none | Term-to-table aliases, JSON, for example `{"supplier":["Vendor"]}` |

### Other environment variables

| Variable | Purpose |
|---|---|
| `NO_COLOR=1` | Disable wizard colors |
| `HERMES_HOME` | Change the Hermes config location |
| `XDG_CONFIG_HOME` (Linux), `APPDATA` (Windows) | Change the profile root directory |
