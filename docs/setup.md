# 手動設定與環境變數

[回首頁](../README.md) · [English](setup.en.md) · [完整參考](reference.md)

自動化、OpenCode 或其他 stdio Client 可使用固定 profile。請將 `connection.json` 與 `policy.json` 放在同一個私有資料夾。

[手動註冊 Client](#手動註冊-client) · [選擇環境變數模式](#環境變數)

## 手動註冊 Client

### 1. 複製連線與 policy 範例

將複本命名為 `connection.json` 與 `policy.json`。

| 情境 | connection.json 範例 | policy.json 範例 |
|---|---|---|
| SQL Server 單庫 | [connection.sqlserver.example.json](../config/connection.sqlserver.example.json) | [policy.example.json](../config/policy.example.json) |
| SQL Server 多庫 | [connection.sqlserver.multi.example.json](../config/connection.sqlserver.multi.example.json) | [policy.sqlserver.multi.example.json](../config/policy.sqlserver.multi.example.json) |
| Oracle | [connection.oracle.example.json](../config/connection.oracle.example.json) | [policy.oracle.example.json](../config/policy.oracle.example.json) |

改 `connection.json` 的 `server`、`database`、`user`。`readonly: true` 時，`policy.json` 的 `active_profile` 用 `readonly`。

### 2. 設定密碼環境變數

依 `connection.json` 的 `credential.key` 設定變數。SQL Server 範例使用 `DBMCP_SQL_PASSWORD`，請以所選 profile 的名稱為準。詳見 [環境變數](#環境變數)。

### 3. 驗證 profile

輸出 `"ok": true` 才繼續。

```bash
db-semantic-mcp doctor --config /絕對路徑/connection.json
```

### 4. 註冊到 Client

用 `command -v db-semantic-mcp` 查指令的絕對路徑。下方範例將 SQL Server profile 註冊到 Claude Code。

```json
{
  "mcpServers": {
    "erp_prod": {
      "command": "/絕對路徑/db-semantic-mcp",
      "args": ["serve", "--config", "/絕對路徑/connection.json"],
      "env": { "DBMCP_SQL_PASSWORD": "${DBMCP_SQL_PASSWORD}" }
    }
  }
}
```

### Client 設定位置與密碼轉傳

| Client | 設定檔 | 密碼變數寫法 |
|---|---|---|
| Claude Code | `.mcp.json` | `"env": {"變數": "${變數}"}` |
| Codex | `.codex/config.toml` 的 `[mcp_servers.名稱]` | `env_vars = ["變數"]` |
| OpenCode | `opencode.json` 的 `mcp.名稱`，`type: "local"`，`command` 為陣列 | `"environment": {"變數": "{env:變數}"}` |
| Hermes Agent | `~/.hermes/config.yaml` | entry 的 `env` 明確列出變數 |
| Cursor、Claude Desktop | 建議改用精靈 | 精靈存 keyring，不用 env |

設定檔只放變數參照，不寫明文密碼。

## 環境變數

| 啟動方式 | 怎麼判斷 | 讀哪些 env |
|---|---|---|
| Profile 模式（建議） | `serve --config` 或 `doctor --config` | 明確參照的連線密碼或 Oracle wallet 密碼 |
| Env 模式（單一連線） | `serve` 不帶 `--config` | 讀 `SEMANTIC_MCP_*` 與目前工作目錄的 `.env` |

> **固定 profile**
>
> `serve --config` 會忽略 `SEMANTIC_MCP_*` 與工作目錄的 `.env`。要調整列數上限、timeout、工具集合，改 `connection.json` 或 `policy.json`。

### Profile 模式：密碼變數

| 變數 | 何時需要 | 說明 |
|---|---|---|
| `credential.key` 指定的名稱 | `credential.storage` 為 `env` | 名稱自訂，只能用英數與底線。**MCP process 必須讀得到**，在終端機 export 不代表 Client 會轉傳 |
| `oracle.wallet_password_env` 指定的名稱 | Oracle Thin TCPS 且 wallet 有密碼 | 同上 |

精靈建立的配置用 keyring 或私有檔案，不需要任何 env。

### Env 模式：`SEMANTIC_MCP_*`

完整清單與情境範例見 [.env.example](../.env.example)。

**連線（必填）**

| 變數 | 預設 | 說明 |
|---|---|---|
| `SEMANTIC_MCP_DATABASE_TYPE` | `sqlserver` | `sqlserver` 或 `oracle` |
| `SEMANTIC_MCP_SERVER` | 無 | 主機、IP、named instance 或 Azure FQDN |
| `SEMANTIC_MCP_DATABASE` | 無 | SQL Server 必填。Oracle 省略時取 service／SID |
| `SEMANTIC_MCP_USER`、`SEMANTIC_MCP_PASSWORD` | 無 | SQL Server 用 Windows 驗證時可省略 |
| `SEMANTIC_MCP_ORACLE` | 無 | Oracle 必填，JSON。`service_name`、`sid`、`dsn` 三選一 |

**連線（選填）**

| 變數 | 預設 | 說明 |
|---|---|---|
| `SEMANTIC_MCP_PORT` | `1433`／`1521` | 依資料庫類型 |
| `SEMANTIC_MCP_ENCRYPT` | `false` | `true` 啟用 TLS。Azure SQL 自動開啟 |
| `SEMANTIC_MCP_WINDOWS_AUTH` | `false` | 僅 Windows 的 SQL Server |
| `SEMANTIC_MCP_SOURCES` | 無 | Oracle DB link 路由，JSON。另需 policy 授權 |

**權限與上限**

| 變數 | 預設 | 說明 |
|---|---|---|
| `SEMANTIC_MCP_POLICY_FILE` | 內建唯讀 | policy JSON 路徑 |
| `SEMANTIC_MCP_POLICY_PROFILE` | 檔案的 `active_profile` | 例如 `read_write_safe` 開啟受限寫入 |
| `SEMANTIC_MCP_MAX_ROWS_RETURNED` | `1000` | SELECT 回傳列數上限 |
| `SEMANTIC_MCP_MAX_ROWS_AFFECTED` | `100` | 寫入影響列數上限 |
| `SEMANTIC_MCP_QUERY_TIMEOUT` | `30` | 秒 |

**工具與 cache**

| 變數 | 預設 | 說明 |
|---|---|---|
| `SEMANTIC_MCP_TOOL_PROFILE` | `all` | `all` 12 個、`explore` 8 個、`maintenance` 3 個、`query` 2 個 |
| `SEMANTIC_MCP_CACHE_PATH` | `./cache/semantic_mcp.db` | 多個 instance 時用絕對路徑 |
| `SEMANTIC_MCP_DISCOVERY_ALIASES` | 無 | 中文詞對應表名，JSON，例如 `{"供應商":["Vendor"]}` |

### 其他環境變數

| 變數 | 用途 |
|---|---|
| `NO_COLOR=1` | 精靈停用色彩 |
| `HERMES_HOME` | 改變 Hermes 設定檔位置 |
| `XDG_CONFIG_HOME`（Linux）、`APPDATA`（Windows） | 改變配置根目錄 |
