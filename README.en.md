# db-semantic-mcp

Let AI agents query SQL Server and Oracle over MCP: browse tables, find relationships, and run SQL within explicit permissions. **Read-only by default.**

[繁體中文](README.zh-TW.md) · [Full reference](docs/reference.en.md) · [Issues](https://github.com/LukeStackLab/db-semantic-mcp/issues)

| Item | Support |
|---|---|
| Databases | SQL Server 2017+, Oracle 19c+ |
| Configured by the wizard | Claude Code, Codex, Cursor, Claude Desktop, Hermes Agent |
| Manual configuration | OpenCode and any other client that supports stdio MCP |
| Requirements | Python 3.11+, [uv](https://docs.astral.sh/uv/getting-started/installation/) |

## 1. Install

```bash
git clone https://github.com/LukeStackLab/db-semantic-mcp.git
cd db-semantic-mcp
uv tool install --python 3.11 --reinstall '.[oracle]'
db-semantic-mcp --version
```

- SQL Server only: replace `'.[oracle]'` with `.`.
- If uv shows a PATH hint: run `uv tool update-shell` and reopen the terminal.
- Not published to PyPI yet. The distribution name is `lukestack-db-semantic-mcp`.

## 2. Configure: pick one path

| Path | Best for | Needs env? |
|---|---|---|
| A. Interactive wizard | Humans at a keyboard | No. The password goes to the system keyring |
| B. Manual files | AI agents, automation, OpenCode | One password environment variable |

### A. Interactive wizard

Run it **in the project that will use the MCP server**:

```bash
db-semantic-mcp setup
```

- Controls: Up/Down to move, Enter to confirm, Space to select multiple clients or databases. The wizard prompts are in Traditional Chinese.
- The wizard tests login and the MCP handshake without writing data. It backs up client files before merging.
- Reload MCP in your client when it finishes. In Hermes, type `/reload-mcp` in the chat.
- Entries are project-scoped by default. For a global install, add `--client <name> --scope global`.

### B. Manual files (use this path for AI agents)

The wizard needs keyboard input, so AI agents should follow these 4 steps instead.

**Step 1: Copy the examples into a private directory.** Put both files in the same directory, named exactly `connection.json` and `policy.json`.

| Scenario | connection.json example | policy.json example |
|---|---|---|
| SQL Server, one database | [connection.sqlserver.example.json](config/connection.sqlserver.example.json) | [policy.example.json](config/policy.example.json) |
| SQL Server, multiple databases | [connection.sqlserver.multi.example.json](config/connection.sqlserver.multi.example.json) | [policy.sqlserver.multi.example.json](config/policy.sqlserver.multi.example.json) |
| Oracle | [connection.oracle.example.json](config/connection.oracle.example.json) | [policy.oracle.example.json](config/policy.oracle.example.json) |

Edit `server`, `database` and `user` in `connection.json`. With `readonly: true`, keep `active_profile` set to `readonly` in `policy.json`.

**Step 2: Set the password environment variable.** Its name is `credential.key` in `connection.json`, for example `DBMCP_SQL_PASSWORD`. See [Environment variables](#3-environment-variables) for the rules.

**Step 3: Verify.** Continue only when the output shows `"ok": true`.

```bash
db-semantic-mcp doctor --config /absolute/path/connection.json
```

**Step 4: Add the MCP entry to your client.** Use the absolute command path from `command -v db-semantic-mcp`. Claude Code example:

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

Config location and password forwarding for each client:

| Client | Config file | How to pass the password variable |
|---|---|---|
| Claude Code | `.mcp.json` | `"env": {"VAR": "${VAR}"}` |
| Codex | `[mcp_servers.NAME]` in `.codex/config.toml` | `env_vars = ["VAR"]` |
| OpenCode | `mcp.NAME` in `opencode.json`, with `type: "local"` and `command` as an array | `"environment": {"VAR": "{env:VAR}"}` |
| Hermes Agent | `~/.hermes/config.yaml` | List the variable in the entry's `env` |
| Cursor, Claude Desktop | Use the wizard instead | The wizard stores the password in the keyring, so no env is needed |

Config files hold variable references only. Never write a plaintext password into them.

## 3. Environment variables

Check how the server starts first. The two modes read completely different variables.

| Mode | How to tell | Variables read |
|---|---|---|
| Profile mode (recommended) | `serve --config` or `doctor --config` | Only the password variable named by `credential.key` |
| Env mode (single connection) | `serve` without `--config` | `SEMANTIC_MCP_*` plus `.env` in the working directory |

> **Most common mistake:** profile mode ignores `SEMANTIC_MCP_*` and `.env` entirely. To change row limits, timeouts or the tool set, edit `connection.json` or `policy.json`.

### Profile mode: password variables

| Variable | When needed | Notes |
|---|---|---|
| Name set in `credential.key` | `credential.storage` is `env` | Your choice of name, letters, digits and underscores only. **The MCP process must see it.** Exporting it in your shell does not mean the client forwards it |
| Name set in `oracle.wallet_password_env` | Oracle Thin TCPS with a password-protected wallet | Same as above |

Profiles created by the wizard use the keyring or a private file and need no env.

### Env mode: `SEMANTIC_MCP_*`

The full list and scenario examples are in [.env.example](.env.example).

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

## 4. Safe defaults

- Only SELECT is allowed by default. Limited writes accept a single `INSERT ... VALUES` or `UPDATE ... WHERE`. DELETE and DDL are always rejected.
- Returned rows, response size and affected rows are all capped, and truncation is flagged.
- MCP policy never grants database permissions. Use a read-only database account.

Details are in the [full reference](docs/reference.en.md).

## More docs

- [Full reference](docs/reference.en.md): multiple databases, Oracle connections and DB links, SQL limits, cache, migration, development and validation.
- [Local Docker demo](docs/local-docker.md): SQL Server and Oracle test databases in containers.
- [Oracle live testing](docs/testing-oracle.md) · [0.8.0 validation evidence](docs/validation-0.8.0.md)

[MIT License](LICENSE)
