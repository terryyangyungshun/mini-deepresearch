# Mini-Deepresearch：自動化AI研究報告產生器

## 專案概要

mini-deepresearch 是一個以多代理人（Agent）協作為核心的自動化研究報告產生工具。使用者只需輸入研究主題，系統即會自動規劃搜尋、彙整資訊並產生高品質 Markdown 研究報告，並附上後續追問建議。適合技術研究、知識整理、快速調查等場景。

## 系統核心重點

- **多代理人 (Multi-agent) 協作**：規劃 (`planner`)、搜尋 (`searcher`)、寫作 (`writer`) 三大代理人分工協作，提升研究品質與效率。
- **平行處理**：搜尋 (`search`) 任務自動平行執行，加速資訊收集。
- **Markdown 輸出**：報告以 Markdown 儲存，便於閱讀、分享與版本控管。
- **可擴充性**：代理人可依需求擴充，支援不同模型與搜尋策略。
- **自動儲存**：每次執行自動產生並儲存研究報告檔案。

## 代理人（Agent）功能一覽表

| 代理人名稱         | 功能說明                                               |
|-------------------|--------------------------------------------------------|
| PlannerAgent      | 依據查詢規劃 5~10 個最佳網路搜尋關鍵字與原因                 |
| SearchAgent       | 依據規劃自動搜尋網路資訊，彙整重點                       |
| WriterAgent       | 整合所有搜尋結果，產生三種內容：1. 摘要（2-3 句話重點），2. 完整 Markdown 研究報告，3. 後續追問建議（可延伸研究主題）         |

## 整體流程（Flow）與資料傳遞

1. **使用者輸入查詢主題**
2. `PlannerAgent` 產生搜尋**關鍵字**與**原因**（多組關鍵字+原因）
3. `SearchAgent` 平行執行多組**網路搜尋**，彙整結果
4. `WriterAgent` 整合所有搜尋資訊，產生 Markdown 研究報告與追問建議
5. 自動儲存報告於 `research_reports/` 目錄

## 原理圖（Schematics）

```mermaid
flowchart TD
    Q[查詢主題] --> P[PlannerAgent<br>產生多組搜尋**關鍵字**+**原因**]
    P -->|query 1<br>reason 1| S
    P -->|query 2<br>reason 2| S
    P -->|...| S
    P -->|query k<br>reason k| S
    S[SearchAgent<br>平行搜尋] -->|search result 1| W
    S -->|search result 2| W
    S -->|...| W
    S -->|search result k| W
    W[WriterAgent<br>整合產生報告] -->|summary 1<br>report 1<br>follow-up 1| R
    W -->|summary 2<br>report 2<br>follow-up 2| R
    W -->|...| R
    W -->|summary k<br>report k<br>follow-up k| R
    R[報告儲存]
```

## 執行過程（Execution）

- 啟動程式後，系統會自動載入環境變數與模型設定。
- 依序呼叫三大代理人，並於終端機即時顯示進度與結果。
- 研究報告自動以主題為檔名儲存於 `research_reports/` 目錄。

## 快速開始（Quick Start）

1. **安裝相依套件**
    ```sh
    pip install rich python-dotenv pydantic openai-agents
    ```

2. **設定環境變數**
    - 請於 `.env` 檔案設定所需模型金鑰與參數。

3. **執行主程式**
    ```sh
    python main.py
    ```

4. **查看研究報告**
    - 於 `research_reports/` 目錄下找到自動產生的 Markdown 報告。

---

> 本專案採用多代理人協作架構，具備良好延展性與可維護性，適合進一步整合自訂工具或外部資料源。