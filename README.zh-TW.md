# db-semantic-mcp

讓 AI agent 透過 MCP 查 SQL Server 與 Oracle：看資料表、找關聯、在授權範圍內執行 SQL。**預設唯讀。**

[English](README.en.md) · [完整參考](docs/reference.md) · [問題回報](https://github.com/LukeStackLab/db-semantic-mcp/issues)

| 項目 | 支援 |
|---|---|
| 資料庫 | SQL Server 2017+、Oracle 19c+ |
| 精靈可直接配置 | Claude Code、Codex、Cursor、Claude Desktop、Hermes Agent |
| 手動配置 | OpenCode 與其他支援 stdio MCP 的 Client |
| 執行需求 | Python 3.11+、[uv](https://docs.astral.sh/uv/getting-started/installation/) |

## 1. 安裝

```bash
git clone https://github.com/LukeStackLab/db-semantic-mcp.git
cd db-semantic-mcp
uv tool install --python 3.11 --reinstall '.[oracle]'
db-semantic-mcp --version
```

- 只用 SQL Server：把 `'.[oracle]'` 換成 `.`。
- 出現 PATH 提示：執行 `uv tool update-shell`，重開終端機。
- 尚未發布到 PyPI。distribution 名稱是 `lukestack-db-semantic-mcp`。

## 2. 配置：二選一

| 路線 | 適合誰 | 需要 env 嗎 |
|---|---|---|
| A. 互動精靈 | 人類，有鍵盤可操作 | 不需要。密碼存系統 keyring |
| B. 手動檔案 | AI agent、自動化、OpenCode | 需要一個密碼環境變數 |

### A. 互動精靈

到**要使用 MCP 的專案目錄**執行：

```bash
db-semantic-mcp setup
```

- 操作：↑／↓ 移動，Enter 確認，Space 勾選多個 Client 或 Database。
- 精靈會測試登入與 MCP 握手，不寫入資料。Client 設定合併前先備份。
- 完成後在 Client 重新載入 MCP。Hermes 在對話輸入 `/reload-mcp`。
- 預設寫成專案 MCP。要全域安裝，加 `--client <名稱> --scope global`。

### B. 手動檔案（AI agent 用這條）

精靈需要鍵盤互動，AI agent 改走以下 4 步。

**步驟 1：複製範例到私有資料夾。** 同一資料夾放兩個檔，檔名固定為 `connection.json` 與 `policy.json`。

| 情境 | connection.json 範例 | policy.json 範例 |
|---|---|---|
| SQL Server 單庫 | [connection.sqlserver.example.json](config/connection.sqlserver.example.json) | [policy.example.json](config/policy.example.json) |
| SQL Server 多庫 | [connection.sqlserver.multi.example.json](config/connection.sqlserver.multi.example.json) | [policy.sqlserver.multi.example.json](config/policy.sqlserver.multi.example.json) |
| Oracle | [connection.oracle.example.json](config/connection.oracle.example.json) | [policy.oracle.example.json](config/policy.oracle.example.json) |

改 `connection.json` 的 `server`、`database`、`user`。`readonly: true` 時，`policy.json` 的 `active_profile` 用 `readonly`。

**步驟 2：設定密碼環境變數。** 變數名稱寫在 `connection.json` 的 `credential.key`，例如 `DBMCP_SQL_PASSWORD`。規則見下方 [環境變數](#3-環境變數)。

**步驟 3：驗證。** 輸出 `"ok": true` 才繼續。

```bash
db-semantic-mcp doctor --config /絕對路徑/connection.json
```

**步驟 4：把 MCP entry 加進 Client 設定。** 指令用絕對路徑，`command -v db-semantic-mcp` 可查到。Claude Code 範例：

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

其他 Client 的設定位置與密碼變數轉傳方式：

| Client | 設定檔 | 密碼變數寫法 |
|---|---|---|
| Claude Code | `.mcp.json` | `"env": {"變數": "${變數}"}` |
| Codex | `.codex/config.toml` 的 `[mcp_servers.名稱]` | `env_vars = ["變數"]` |
| OpenCode | `opencode.json` 的 `mcp.名稱`，`type: "local"`，`command` 為陣列 | `"environment": {"變數": "{env:變數}"}` |
| Hermes Agent | `~/.hermes/config.yaml` | entry 的 `env` 明確列出變數 |
| Cursor、Claude Desktop | 建議改用精靈 | 精靈存 keyring，不用 env |

設定檔只放變數參照，不寫明文密碼。

## 3. 環境變數

先看你用哪種啟動方式，兩種的 env 規則完全不同。

| 啟動方式 | 怎麼判斷 | 讀哪些 env |
|---|---|---|
| Profile 模式（建議） | `serve --config` 或 `doctor --config` | 只讀 `credential.key` 指定的密碼變數 |
| Env 模式（單一連線） | `serve` 不帶 `--config` | 讀 `SEMANTIC_MCP_*` 與目前工作目錄的 `.env` |

> **最常踩的坑：** Profile 模式完全忽略 `SEMANTIC_MCP_*` 與 `.env`。要調整列數上限、timeout、工具集合，改 `connection.json` 或 `policy.json`。

### Profile 模式：密碼變數

| 變數 | 何時需要 | 說明 |
|---|---|---|
| `credential.key` 指定的名稱 | `credential.storage` 為 `env` | 名稱自訂，只能用英數與底線。**MCP process 必須讀得到**，在終端機 export 不代表 Client 會轉傳 |
| `oracle.wallet_password_env` 指定的名稱 | Oracle Thin TCPS 且 wallet 有密碼 | 同上 |

精靈建立的配置用 keyring 或私有檔案，不需要任何 env。

### Env 模式：`SEMANTIC_MCP_*`

完整清單與情境範例見 [.env.example](.env.example)。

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

## 4. 安全預設

- 預設只允許 SELECT。受限寫入只接受單一 `INSERT ... VALUES` 或 `UPDATE ... WHERE`，DELETE 與 DDL 一律拒絕。
- 回傳列數、回應大小、影響列數都有上限，超過會標示截斷。
- MCP policy 不會授予資料庫權限。建議用唯讀資料庫帳號。

細節見 [完整參考](docs/reference.md)。

## 更多文件

- [完整參考](docs/reference.md)：多庫、Oracle 連線與 DB link、SQL 限制、cache、舊版遷移、開發驗證。
- [本機 Docker 示範](docs/local-docker.md)：用容器建立 SQL Server／Oracle 測試環境。
- [Oracle 實機測試](docs/testing-oracle.md) · [0.8.0 驗證紀錄](docs/validation-0.8.0.md)

[MIT License](LICENSE)
