# db-semantic-mcp

**SQL Server 與 Oracle 的資料庫語意層，透過 MCP 提供給 AI agent。**

用業務詞彙找出可能的資料表，從資料庫 metadata 確認欄位和 JOIN 路徑，再依授權驗證或執行原生 SQL。連線預設唯讀。

[English](README.en.md) · [手動設定](docs/setup.md) · [完整參考](docs/reference.md) · [Docker 示範](docs/local-docker.md)

## 🧭 從業務問題找到查詢依據

> **「各租戶中，每位客戶的訂單總額是多少？」**

| 工作 | 工具 | Agent 取得的依據 |
|---|---|---|
| 找到資料表 | `discover_relevant_tables` | 依 metadata 和自訂別名排序的候選表 |
| 確認欄位與關聯 | `describe_table`、`find_join_path` | 欄位、外鍵與複合鍵的欄位配對。多條路徑可供比對 |
| 驗證與查詢 | `plan_or_execute_query` | `validate` 模式先檢查 SQL。執行結果附來源資訊與完整性旗標 |

[SQL Server 示範](docs/local-docker.md#模擬資料與查詢)中的 `Orders` 與 `Customers` 以 `TenantId`、`CustomerId` 兩個欄位 JOIN。Agent 可從複合外鍵確認這兩組欄位配對，避免串到其他租戶的客戶。

## 🔌 連線範圍由你設定

| 資料庫 | 可設定的範圍 |
|---|---|
| SQL Server 2017+ | 單庫，或同一台伺服器上的多庫。跨庫 SELECT 需逐一通過來源授權 |
| Oracle 19c+ | Thin／Thick、本機 schema，以及透過既有 DB link 明確授權的遠端來源 |

MCP policy 與資料庫權限共同限制可見物件和可執行操作。工具限制回傳列數與大小，並標示截斷。實測版本與寫入條件見 [完整參考](docs/reference.md)。

## ⚡ 安裝並連線

使用 Python 3.11+ 與 [uv](https://docs.astral.sh/uv/getting-started/installation/)，從此倉庫安裝 `lukestack-db-semantic-mcp`。

```bash
git clone https://github.com/LukeStackLab/db-semantic-mcp.git
cd db-semantic-mcp
uv tool install --python 3.11 --reinstall '.[oracle]'
db-semantic-mcp --version
```

只連 SQL Server 時，將 `'.[oracle]'` 改為 `.`。若終端機找不到指令，請執行 `uv tool update-shell` 後重開終端機。

在要使用 MCP 的專案目錄執行精靈。

```bash
db-semantic-mcp setup
```

精靈支援 **Claude Code、Codex、Cursor、Claude Desktop、Hermes Agent**，會驗證登入與 MCP 握手，並備份要修改的 Client 設定。完成後重新載入 MCP，Hermes 可用 `/reload-mcp`。

AI agent、自動化、OpenCode 或其他 stdio Client 可直接使用 [手動設定指南](docs/setup.md)。

## 📚 文件導覽

| 我想做什麼 | 從這裡開始 |
|---|---|
| 設定 Client、憑證或環境變數 | [手動設定與環境變數](docs/setup.md) |
| 查 SQL 限制、Oracle DB link、多庫或 cache | [完整參考](docs/reference.md) |
| 用模擬資料試查詢 | [本機 Docker 示範](docs/local-docker.md) |
| 核對實測範圍與步驟 | [實機測試](docs/testing-oracle.md) · [驗證紀錄索引](docs/reference.md#驗證紀錄) |
| 查看版本變更或回報問題 | [CHANGELOG](CHANGELOG.md) · [GitHub Issues](https://github.com/LukeStackLab/db-semantic-mcp/issues) |

[MIT License](LICENSE)
