# MCP（模型上下文協定）深度解析：架構、實作、安全與落地指南

— 面向技術決策者、平台工程師與安全架構師 —

## 報告提要與閱讀導覽

- 為何關注 MCP：MCP（Model Context Protocol）是 2024 年由 Anthropic 推出的開放標準與開源生態，旨在標準化 LLM 與外部工具/資料源的整合與交互，降低「N×M 整合」成本，為 AI 應用帶來可組合、可治理、可審計的連接層。
- 本文做什麼：
  - 梳理 MCP 的設計哲學、角色與原語（tools/resources/prompts）
  - 解析通訊（JSON‑RPC 2.0）與傳輸（STDIO、SSE/HTTP）
  - 給出上手實作骨架、序列圖與範例
  - 深入安全、治理、效能、運維最佳實踐
  - 對比既有框架（如 function calling、LangChain 等）與常見誤區
  - 提供落地檢核清單與資源
- 讀者對象：
  - 技術決策者：評估引入 MCP 的技術與商業價值
  - 平台/工具開發者：設計 MCP 伺服器與接入工作流
  - 安全/合規團隊：建立風險模型與治理控制

提示：本文包含部分對 2024-10 之後生態發展的次要參考，請在導入前以官方文件與實測為準（尤其是社群專案健康度與第三方安全性）。

---

## 大綱（Outline）

1. 什麼是 MCP：背景、定位與價值
2. 整體架構與角色分工：Host / Client / Server
3. 協定原語與能力模型：Tools、Resources、Prompts、Client 能力
4. 通訊與傳輸：JSON‑RPC 2.0，STDIO 與 SSE/HTTP，串流與生命週期
5. 訊息與型別：發現、呼叫、錯誤與 JSON Schema
6. SDK 與生態：TypeScript、Python、Go、C# 等；典型 Host 與可重用 Server
7. 上手實作與範例：最小可行 MCP Server、序列圖、配置與測試
8. 常見應用場景：IDE 助手、企業工作流、資料/網路存取、內部系統連結
9. 安全與治理：威脅模型、最小權限、審計與供應鏈風險防範
10. 效能與可靠性：併發、快取、降載、觀測性與回復策略
11. 與其他框架/協定比較：Function calling、工具生態與代理框架的互補
12. 部署與運維：秘鑰管理、版本相容、容器化與監控告警
13. 發展現況、研究與趨勢：標準成熟度、可移植性與落地建議
14. 實作藍圖與檢核清單：從 PoC 到生產的路線圖
15. 參考資源與延伸閱讀
16. 附錄：範例訊息結構、ASCII 序列圖

---

## 1. 什麼是 MCP：背景、定位與價值

MCP（Model Context Protocol）是為 AI 系統（尤其是 LLM）設計的開放通訊協定與生態標準，核心目標是把「模型與外部世界互動」這件事，抽象為穩定、可重用、可治理的通道。傳統上，開發者需為每個模型與每種工具/資料源手寫整合，導致 N×M 的爆炸式成本與安全風險。MCP 將這個問題收斂為「一次整合，多處複用」：

- 工具與資料源依協定暴露能力（MCP Server）
- 應用（Host）內嵌或配置 MCP Client，讓模型以統一方式探索與呼叫這些能力
- 治理、安全與審計則集中在協定層與 Host 交互流程中落實

定位上，MCP 是「連接層」而非「代理框架」。它不決定何時呼叫工具，也不綁定特定推理策略；反之，它提供通用的「發現、描述、呼叫、回傳」機制，讓各種代理/工作流框架得以在其上方運作，並以一致的方式接入外部世界。

關鍵價值：
- 降低整合成本：一次適配，多模型/多 Host 通用
- 安全與治理可標準化：許可請求、審計事件、最小權限可在協定與 Host 層實施
- 生態可組合：不同 Server 可被同一 Host 與模型協同使用
- 可移植性：工具與資料存取能力可跨應用遷移

---

## 2. 整體架構與角色分工：Host / Client / Server

MCP 採用清晰的三層角色：
- Host（宿主應用）：觸發與編排整體流程。例如桌面 IDE、聊天應用、企業代理平台。Host 通常提供使用者介面、權限/設定、審計與策略，並內嵌 MCP Client。
- Client（客戶端庫/代理）：遵循 MCP 協定呼叫 Server，進行「能力探索、資源檢索、工具呼叫」等。Client 對上連接 Host，對下與一個或多個 Server 溝通。
- Server（伺服器）：對外暴露能力，包括工具（tool）、資源（resource）與提示（prompt）。Server 自身可調用 API、檔案系統、資料庫或業務系統。

典型資料流：
1) 使用者在 Host 發起任務 → 2) 模型（或代理策略）決定需要外部能力 → 3) Client 向一個或多個 MCP Server 探索/呼叫 → 4) Server 執行動作或讀取資料 → 5) 結果回傳 Client → 6) Host 呈現或納入後續推理上下文。

---

## 3. 協定原語與能力模型

MCP 定義了三類核心原語（primitives），以及若干 Client 端能力：

- Tools（工具）
  - 用途：執行副作用操作或同步任務（如發送 HTTP、查 DB、寫檔、觸發工作流）。
  - 介面：支援發現（list）、描述（含輸入/輸出 JSON Schema）、呼叫（call）。
  - 風險：有副作用，須嚴格許可與審計。

- Resources（資源）
  - 用途：讀取型與上下文豐富化資源（如檔案、網頁、文件片段）。
  - 介面：支援發現（list）、讀取（read/get）。
  - 風險：可能引入提示注入或敏感資訊外洩風險。

- Prompts（提示模板）
  - 用途：預先定義可重用的提示片段，供模型在不同任務中調取。
  - 介面：支援列出（listPrompts）、取得（getPrompt）。

- Client 能力（由 Host/Client 暴露給 Server）
  - 例如：抽樣/生成（sampling）、日誌（logging）、進度回報（progress）、人機互動請求（如需要使用者補充資訊/授權）。實際可用能力依 Host/Client 實作而異。

這些原語與能力構成了 MCP 的語義基礎，使模型能「先發現後使用」，並以型別化（JSON Schema）的方式約束輸入輸出。

---

## 4. 通訊與傳輸：JSON‑RPC 2.0、STDIO 與 SSE/HTTP

- 通訊協定：JSON‑RPC 2.0
  - 優點：輕量、易於實作、跨語言；天然適合請求/回應與雙向通知。

- 傳輸層常見模式：
  - STDIO：以標準輸入/輸出管道溝通，常用於本機或子行程模式（例如 Host 啟動本機 Server）。
  - SSE/HTTP：以 HTTP 建立控制平面，資料透過 Server‑Sent Events 串流（單向伺服器推送）傳送事件與回應；適合遠端 Server。

- 連線生命週期：
  1) 初始化（initialize/handshake）→ 2) 能力宣告（capabilities）→ 3) 互動期（list/get/call/notifications/streaming）→ 4) 結束（shutdown/exit）。

- 串流與分塊：
  - 工具呼叫與資源讀取可分片回傳（例如大檔案/長輸出），Host 可邊收邊顯示或累積至上下文管理器。

---

## 5. 訊息與型別：發現、呼叫、錯誤與 JSON Schema

範例（示意）：

- 列出工具
```json
{
  "jsonrpc": "2.0",
  "id": 1,
  "method": "tools/list",
  "params": {}
}
```
回應：
```json
{
  "jsonrpc": "2.0",
  "id": 1,
  "result": {
    "tools": [
      {
        "name": "http_get",
        "description": "Perform HTTP GET request",
        "inputSchema": {
          "type": "object",
          "properties": {"url": {"type": "string", "format": "uri"}},
          "required": ["url"]
        }
      }
    ]
  }
}
```

- 呼叫工具
```json
{
  "jsonrpc": "2.0",
  "id": 2,
  "method": "tools/call",
  "params": {
    "name": "http_get",
    "arguments": {"url": "https://example.com"}
  }
}
```
回應（可能分片或一次給定）：
```json
{
  "jsonrpc": "2.0",
  "id": 2,
  "result": {
    "content": "<html>..." ,
    "meta": {"status": 200, "headers": {"content-type": "text/html"}}
  }
}
```

- 錯誤與診斷：
  - 使用 JSON‑RPC 的錯誤欄位（code, message, data）
  - 建議在 data 中提供可觀測性所需資訊（correlationId、hint、retryAfter）

- JSON Schema 實務建議：
  - 清楚標註 required、format、enum 與合理邊界（min/max）
  - 對輸出亦提供 schema（有助於 Host 驗證與後續自動化）
  - 結合範例（examples）提升可用性

---

## 6. SDK 與生態：語言支援與常見 Host/Server

- 官方/主流 SDK 生態（以 2024 後期為參考基準，實際情況請以官方倉庫為準）：
  - TypeScript/JavaScript：提供完整協定實作，支援 Client 與 Server、STDIO 與 SSE。
  - Python：常用於資料與自動化場景的 Server 實作。
  - Go、C#：社群與廠商正陸續提供實作（實際維護狀態需個別核實）。

- 常見 Host 類型：
  - 桌面/IDE：本機工具與檔案系統整合、原始碼索引與自動修復、DB/HTTP 存取
  - 企業代理平台：跨系統流程自動化、票務/CRM/ERP 連動
  - 研究工具：與文獻管理、檢索系統整合

- 可重用 Server 範型：
  - Web/HTTP 工具（GET/POST/爬取、解析）
  - Git/檔案系統/資料庫（PostgreSQL/SQLite）
  - 雲服務橋接（Secrets 管理、雲儲存、訊列/事件）

實務提醒：第三方 SDK/Server 的健康度、維護性與安全性差異很大；導入前應審視版本活躍度、CI 覆蓋、授權、與安全公告。

---

## 7. 上手實作與範例

這裡以「最小可行（Minimal）」MCP Server 示意流程，展示如何暴露一個簡單工具與一個資源。

- 設計目標：
  - 工具：`search_docs`，依關鍵字搜尋本地索引
  - 資源：`/docs/index`，回傳索引摘要

- TypeScript（示意，非對應任何特定 SDK 版本）：
```ts
import { createServer, stdioTransport } from "@mcp/example"; // 示意

const server = createServer({
  tools: [
    {
      name: "search_docs",
      description: "Search local docs index by keyword",
      inputSchema: {
        type: "object",
        properties: { q: { type: "string", minLength: 1 } },
        required: ["q"]
      },
      handler: async ({ q }) => {
        const results = await searchIndex(q); // 實作略
        return { items: results.slice(0, 5) };
      }
    }
  ],
  resources: [
    {
      uri: "mcp://local/docs/index",
      description: "Local docs index summary",
      read: async () => ({ summary: await loadIndexSummary() })
    }
  ],
  prompts: []
});

server.listen(stdioTransport());
```

- Python（示意）：
```python
from mcp_example import Server, stdio

server = Server()

@server.tool(
    name="search_docs",
    description="Search local docs index by keyword",
    schema={
        "type": "object",
        "properties": {"q": {"type": "string", "minLength": 1}},
        "required": ["q"],
    },
)
def search_docs(q: str):
    return {"items": search_index(q)[:5]}

@server.resource("mcp://local/docs/index")
def docs_index():
    return {"summary": load_index_summary()}

server.listen(stdio())
```

- Host 端配置步驟（範例）：
  1) 在 Host 設定檔新增一個本機 Server，啟動命令為 `node ./server.js` 或 `python server.py`
  2) 指定傳輸為 STDIO，並可配置環境變數（例如資料路徑、金鑰）
  3) 在 Host UI 中確認能列出 `search_docs` 工具與 `mcp://local/docs/index` 資源
  4) 嘗試在對話中請模型使用 `search_docs`，並檢視審計日誌

- 簡化序列圖（ASCII）：
```
User -> Host: 啟動任務
Host -> Client: 需要搜尋 docs
Client -> Server: tools/list
Server -> Client: [search_docs]
Client -> Server: tools/call { name: search_docs, args: { q: "MCP" } }
Server -> Client: result { items: [...] }
Client -> Host: 回傳結果
Host -> User: 呈現與後續建議
```

---

## 8. 常見應用場景

- IDE/開發者體驗（DX）
  - 以 MCP Server 封裝 Git、檔案系統、測試/建置命令，模型可進行程式碼瀏覽、差異分析與自動修復提案
  - 加上安全閘道：對「寫檔/執行命令」工具設置明確的使用者授權步驟與審計

- 資料檢索與企業工作流
  - 封裝 DB 查詢、報表生成、工單/CRM 操作；LLM 藉由 tools/resources 協調自動化流程
  - 搭配 Prompt 模板，標準化企業任務指令與產出格式

- 網路資源取用與知識整合
  - HTTP 工具 + 抽取/清洗 + 索引查詢，形成可追蹤與審計的瀏覽/引用鏈

- 內部系統橋接
  - 將微服務 API、消息佇列、資料湖等，以 MCP Server 抽象成工具與資源，便於跨部門重用

實務要點：對「具副作用」的工具設定細粒度許可與防呆；對「高風險資料」資源施行遮罩與最小暴露（例如僅提供必要欄位/視圖）。

---

## 9. 安全與治理

MCP 擴大了 AI 與外部世界的連接，安全面與供應鏈風險隨之增加。建議從以下面向建立整體安全架構：

- 威脅模型（例）：
  - 提示/內容注入（來自資源或第三方頁面）誘導模型濫用工具
  - 惡意或被入侵的 MCP Server 濫權或外洩資料
  - 工具描述/中繼資訊被污染，誘導模型錯選工具
  - 秘鑰/憑證管理不當導致橫向移動

- 設計原則：
  - 最小權限（Least Privilege）：工具按職責分隔、限制可操作資源與作用範圍
  - 人在回路（HITL）：對高風險操作（寫入、刪除、金流）要求顯式授權
  - 防禦縱深（Defense-in-Depth）：沙箱化（檔案/網路/系統呼叫）、多層輸入驗證與輸出過濾
  - 可觀測性與可審計性：結合唯一請求 ID、完整審計日誌、事後取證友善格式

- 具體措施：
  - 工具白名單與使用者/角色綁定（RBAC/ABAC）
  - 對資源進行清洗與標註（來源、可信度、敏感度）並加入 DLP 規則
  - 供應鏈把關：對第三方 Server 進行原始碼審查、SCA（軟體成分分析）、簽章與版本固定
  - 秘鑰與配置：集中式密鑰管理（KMS）、短期憑證、避免把憑證下放到模型可見內容
  - 紅隊演練與安全基準：用「惡意提示」「嵌入指令」測試模型是否濫用工具

- 合規：
  - 保留最小必要資料與刪除策略，對個資與敏感欄位做遮罩/假名化
  - 導出審計報告支援內控/外部稽核需求（GDPR/SOC 2/ISO 27001 等）

---

## 10. 效能與可靠性

- 併發與資源用量：
  - Server 側對工具呼叫進行併發控制與節流，避免過載
  - 對長工時任務採用非同步回報或分塊串流

- 快取與重用：
  - 對純讀取資源與可重現工具結果加入快取（含 ETag/版本號）
  - 在 Host 層做上下文記憶與引用，以減少重複呼叫

- 降載與重試：
  - 標準化錯誤碼與 retryAfter，讓 Host/Client 採用指數回退
  - 當外部依賴不可用時提供降級（例如回傳摘要或延後執行）

- 觀測性：
  - 指標：QPS、P95 延遲、成功率、錯誤碼分佈、工具/資源命中率
  - 日誌：結合請求 ID、使用者/會話、工具名稱、入參摘要（注意隱私）

- 高可用：
  - 多副本與滾動升級；對關鍵工具提供讀寫隔離或影子流量

---

## 11. 與其他框架/協定比較（互補關係）

- 與「Function Calling/Tools API」：
  - 相同點：皆讓模型可型別化地呼叫外部能力
  - 差異：MCP 著重在跨應用、跨語言、跨工具的「可移植連接層」，定義了發現、列表與資源/提示的通用模式；而 Function Calling 常綁定於單一供應商或模型 API 生態

- 與代理/工作流框架（如 LangChain 等）：
  - MCP 不負責推理與決策流程（何時用工具），而是成為工具與資源的標準化接入層；可被代理框架作為底層能力

導入建議：把 MCP 視為「工具/資料接入的標準界面」，在其上自由選擇代理策略與模型供應商，避免供應商鎖定。

---

## 12. 部署與運維實務

- 容器化與分環境：
  - 將 Server 容器化，依環境（dev/stage/prod）注入不同憑證與資源路徑

- 設定與機密：
  - 使用密鑰管理（KMS/Secrets Manager），避免平明文/硬編碼
  - 以環境變數或掛載檔案提供憑證，Host 不應將祕密暴露於模型上下文

- 版本管理與相容性：
  - 鎖定協定版本與 SDK 次版本；以特性旗標控制新功能曝露
  - 在 CI 中加入契約測試（Contract Test）與相容性驗證

- 監控與告警：
  - 以 APM/日誌平台集中化觀測；針對高風險工具失敗率、延遲與異常輸出觸發告警

---

## 13. 發展現況、研究與趨勢

- 標準成熟度：
  - 已形成明確原語（tools/resources/prompts）與通用通訊模式（JSON‑RPC），但生態仍在快速演進

- 生態採用：
  - 多個主流廠商與工具鏈開始探索與接入；實際採用度請以官方公告與各 Host 支援列表為準

- 學術與產業觀察：
  - 研究議題集中於：工具濫用防護、提示注入與跨工具攻擊、Server 健康度與維護性、整合在垂直領域（如醫療、工程）的可驗證性與合規
  - 由於文獻與專案快速更新，建議在落地前再次核驗來源時效與可信度

- 趨勢：
  - 「能力市場化」與「可組合代理」：以 MCP 為膠水連接多工具與多代理
  - 「治理內建化」：在 Host 層系統性加入許可、審計、風險引擎與策略推導

---

## 14. 實作藍圖：從 PoC 到生產

- PoC（1–2 週）
  - 選定 1 個 Host、1–2 個高價值場景
  - 以最小 Server 封裝關鍵能力（1–3 個工具/資源）
  - 建立基本審計與手動許可流程

- MVP（1–2 月）
  - 擴充為多 Server、多工具；落實 RBAC 與 Secrets 管理
  - 建立觀測性與快取；擬定失敗/降級策略
  - 引入安全掃描與紅隊測試用例

- 生產化（持續）
  - 合規介接（DLP、資料分域、留存與刪除）
  - 供應鏈控管與版本治理；自動化回歸與契約測試
  - 成本/效能優化與 A/B 實驗

---

## 15. 落地檢核清單（精選）

- 協定與 SDK
  - [ ] 鎖定協定版本與 SDK 版本，建立契約測試
  - [ ] 為工具/資源輸入輸出制定 JSON Schema 與範例

- 安全
  - [ ] 高風險工具需 HITL 授權與審計
  - [ ] 資源輸入與輸出清洗（避免注入與敏感資料外洩）
  - [ ] 秘鑰集中管理，最小權限與短期憑證
  - [ ] 第三方 Server/SKD 供應鏈檢查（簽章、SCA、維護狀況）

- 效能與可靠性
  - [ ] 併發/節流/超時/重試策略
  - [ ] 快取與分塊串流；降級策略到位
  - [ ] 監控指標與告警規則

- 運維與合規
  - [ ] 日誌與審計可追蹤人、工具、資源與輸入摘要
  - [ ] 留存/刪除政策與 DLP 規則
  - [ ] 版本管理、相容策略與回滾流程

---

## 16. 參考資源與延伸閱讀（建議以官方與一手資料為準）

- 官方規格與原始碼（建議首選）：
  - Model Context Protocol 官方 GitHub 倉庫（協定、範例、SDK 連結）
- 開發者文件與快速上手：
  - 官方文件入口與 Quick Start（依當前版本檢視）
- 生態與案例：
  - 由主流 Host/平台公布的支援列表、樣板專案與安全指南
- 安全與治理：
  - 提示注入與工具濫用的通用防護指南
  - 供應鏈安全（SLSA、SCA）、金鑰管理（KMS）、合規框架資料

註：網路上對 MCP 的二手彙整與新聞文章品質不一，且更新迅速；導入前請回到官方倉庫與文件核對細節（尤其是訊息命名、欄位與錯誤碼）。

---

## 附錄 A：更完整的序列互動示意

1) 初始化與能力宣告：
```
Client -> Server: initialize { clientInfo, capabilities }
Server -> Client: initialized { serverInfo, capabilities }
Client -> Server: tools/list, resources/list, prompts/list
Server -> Client: [...]
```

2) 工具呼叫與串流回應：
```
Client -> Server: tools/call { name: "run_sql", args: {...} }
Server -> Client: progress { percent: 30 }
Server -> Client: chunk { rows: [...] }
Server -> Client: result { meta: { elapsedMs: 1200 } }
```

3) 資源讀取：
```
Client -> Server: resources/read { uri: "mcp://repo/README.md" }
Server -> Client: result { content: "# ..." }
```

---

## 附錄 B：訊息與錯誤碼設計建議

- 對常見情況制定細分錯誤碼：
  - 4xx：參數/授權/不存在/配額
  - 5xx：外部依賴失效/暫時性錯誤/未處理例外
- 在 data 區塊放入可協助恢復的訊息（例如 retryAfter、可用替代工具）
- 對重要工具加入「dryRun」模式，用於安全演練與除錯

---

## 結語

MCP 把「AI 與外部世界」的連接抽象為可攜、可治理、可審計的協定層，既降低整合成本，也為大規模、安全可控的 AI 應用鋪路。從實務角度，成功落地的關鍵在於：
- 清楚的契約與型別（JSON Schema）
- 嚴格的權限與審計（HITL、最小權限、供應鏈防護）
- 健全的效能/可靠性工程（快取、併發、降載、觀測性）
- 與代理策略/框架的良好分層（MCP 做連接，代理做決策）

建議以一個可衡量價值的小場景起步，逐步演進到企業級治理與可觀測性，讓 MCP 成為您 AI 能力版圖中的穩定基座。