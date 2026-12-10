# db-semantic-mcp

**A database semantic layer for SQL Server and Oracle, exposed to AI agents through MCP.**

Use business terms to find candidate tables, check columns and join paths against database metadata, then validate or run native SQL within configured permissions. Connections default to read-only.

[繁體中文](README.md) · [Manual setup](docs/setup.en.md) · [Full reference](docs/reference.en.md) · [Docker demo](docs/local-docker.md)

## 🧭 From a business question to query evidence

> **“What is the total order amount for each customer in each tenant?”**

| Task | Tool | Evidence for the agent |
|---|---|---|
| Find tables | `discover_relevant_tables` | Candidate tables ranked using metadata and configured aliases |
| Check columns and joins | `describe_table`, `find_join_path` | Columns, foreign keys, and column pairs for composite keys. Compare paths when several exist |
| Validate and query | `plan_or_execute_query` | Use `validate` mode to check SQL first. Execution results include source and completeness fields |

In the [SQL Server demo](docs/local-docker.md#模擬資料與查詢), `Orders` joins to `Customers` on both `TenantId` and `CustomerId`. The composite key gives the agent the two column pairs it needs to avoid joining across tenants.

## 🔌 Define the connection scope

| Database | Configurable scope |
|---|---|
| SQL Server 2017+ | One database or several on the same server. Cross-database SELECT checks authorization for each source |
| Oracle 19c+ | Thin or Thick mode, local schemas, and explicitly authorized remote sources through existing DB links |

MCP policy and database permissions both constrain visible objects and allowed operations. Tools cap result rows and size and flag truncation. See the [full reference](docs/reference.en.md) for tested versions and write restrictions.

## ⚡ Install and connect

Install the `lukestack-db-semantic-mcp` distribution from this repository with Python 3.11+ and [uv](https://docs.astral.sh/uv/getting-started/installation/).

```bash
git clone https://github.com/LukeStackLab/db-semantic-mcp.git
cd db-semantic-mcp
uv tool install --python 3.11 --reinstall '.[oracle]'
db-semantic-mcp --version
```

For SQL Server only, use `.` in place of `'.[oracle]'`. If your terminal cannot find the command, run `uv tool update-shell` and reopen it.

Run the wizard in the project that will use the MCP server.

```bash
db-semantic-mcp setup
```

The Traditional Chinese wizard configures **Claude Code, Codex, Cursor, Claude Desktop, and Hermes Agent**. It checks login and the MCP handshake and backs up client settings before editing them. Reload MCP afterward. In Hermes, use `/reload-mcp`.

For AI agents, automation, OpenCode, and other stdio clients, see [manual setup](docs/setup.en.md).

## 📚 Documentation

| I want to | Start here |
|---|---|
| Configure a client, credentials, or environment variables | [Manual setup and environment variables](docs/setup.en.md) |
| Check SQL limits, Oracle DB links, multiple databases, or cache behavior | [Full reference](docs/reference.en.md) |
| Try a query with sample data | [Local Docker demo](docs/local-docker.md) |
| Check live test coverage or reproduce a test | [Live test guide](docs/testing-oracle.md) · [Validation records](docs/reference.en.md#validation-records) |
| Review changes or report an issue | [CHANGELOG](CHANGELOG.md) · [GitHub Issues](https://github.com/LukeStackLab/db-semantic-mcp/issues) |

[MIT License](LICENSE)
