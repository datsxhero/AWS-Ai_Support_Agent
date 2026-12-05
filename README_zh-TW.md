# AI 智慧客服代理系統

**Udacity AWS AI Engineering Nanodegree — Project 2**

[English](README.md) | [繁體中文](README_zh-TW.md)

本專案使用 **Amazon Bedrock AgentCore** 與 **Strands Agents SDK** 建置 AI 智慧客服代理系統，整合外部工具、檢索增強生成（RAG）、持久化記憶、程式碼執行與網頁瀏覽，支援多輪客服對話。

本專案為 Udacity AWS AI Engineering Nanodegree 課程的一部分，以 Udacity 提供的 Starter Code 為基礎，加入個人實作、功能擴充與問題排除。

---

## 1. 專案介紹

本專案的目標是為一個虛構的電子商務平台建置智慧客服代理。

不同於只依賴大型語言模型生成回答的聊天機器人，本系統整合外部服務與資料來源，使 AI Agent 能夠執行實際的客服任務。

### 核心功能

| 功能 | 說明 | AWS 服務／技術 |
|---|---|---|
| 訂單追蹤 | 查詢訂單與物流資訊 | AWS Lambda、AgentCore Gateway |
| 退款處理 | 透過後端工具提交退款請求 | AWS Lambda、AgentCore Gateway |
| 商品與政策問答 | 檢索商品及退換貨政策資訊 | Amazon Bedrock Knowledge Bases、RAG |
| 跨 Session 記憶 | 保留客戶資訊與偏好 | Amazon Bedrock AgentCore Memory |
| 會員折扣計算 | 在程式碼沙盒中執行折扣計算 | AgentCore Code Interpreter |
| 網頁瀏覽 | 透過瀏覽器工具取得即時網頁資訊 | AgentCore Browser |

## 2. 系統架構

本系統以 Strands Agents SDK 作為 Agent 編排框架，並使用 Amazon Bedrock AgentCore 提供 Agent 執行環境與工具整合能力。

```mermaid
flowchart TB
    U[Customer 客戶] --> R[AgentCore Runtime]
    R --> A[Strands Agent]

    A --> G[AgentCore Gateway]
    G --> L1[Order Tracker Lambda]
    G --> L2[Refund Processor Lambda]

    A --> K[Knowledge Base Retrieval]
    K --> KB[Amazon Bedrock Knowledge Base]

    A --> M[AgentCore Memory]
    A --> CI[Code Interpreter]
    A --> B[AgentCore Browser]

    L1 --> AP[Order Tracking API]
    L2 --> AP
```

### 架構元件

- **AgentCore Runtime：** 部署並執行 AI 客服代理。
- **Strands Agents SDK：** 負責 Agent 的推理、工具調用與對話流程。
- **AgentCore Gateway：** 透過 MCP 將外部後端功能提供給 Agent 使用。
- **AWS Lambda：** 提供訂單追蹤與退款處理功能。
- **Amazon Bedrock Knowledge Bases：** 透過檢索機制提供商品與政策資訊。
- **AgentCore Memory：** 支援客戶資訊的檢索與跨 Session 記憶。
- **AgentCore Code Interpreter：** 在隔離的程式碼執行環境中進行會員折扣計算。
- **AgentCore Browser：** 提供網頁瀏覽與即時資訊取得能力。

## 3. 技術架構與使用工具

| 類別 | 技術 |
|---|---|
| 程式語言 | Python |
| Agent Framework | Strands Agents SDK |
| AI 模型 | Amazon Nova 2 Lite |
| Agent 執行環境 | Amazon Bedrock AgentCore Runtime |
| 工具整合 | AgentCore Gateway、Model Context Protocol（MCP） |
| Serverless Functions | AWS Lambda |
| API 整合 | Amazon API Gateway |
| 知識檢索 | Amazon Bedrock Knowledge Bases |
| 記憶功能 | Amazon Bedrock AgentCore Memory |
| 程式碼執行 | AgentCore Code Interpreter |
| 網頁存取 | AgentCore Browser |
| 雲端監控 | Amazon CloudWatch |
| 套件管理 | uv |

## 4. 核心實作

### 4.1 Agent 初始化與 Runtime

使用 `BedrockAgentCoreApp` 與 `@app.entrypoint` 建立 Agent 執行入口，整合 Strands Agent、Bedrock 模型與 AgentCore 服務。

### 4.2 透過 MCP Gateway 整合外部工具

使用 `MCPClient` 與 `streamable_http_client` 連接 AgentCore Gateway，將後端 Lambda 功能整合至 Agent。

包含：
- 查詢訂單資訊。
- 提交退款請求。

### 4.3 Retrieval-Augmented Generation（RAG）

實作 `search_knowledge_base`，透過 Amazon Bedrock Knowledge Base Retrieve API 檢索相關資料。

將檢索結果提供給 Agent 作為回答商品資訊與政策問題的依據。

### 4.4 跨 Session 記憶

實作自訂 `MemoryHook` 管理客戶上下文。

主要流程包含：
- 從 Memory Namespace 取得客戶資訊。
- 將相關上下文加入新的對話。
- 儲存已完成的客戶與客服互動紀錄。

讓 Agent 能夠在不同 Session 之間保留客戶姓名、溝通偏好等資訊。

### 4.5 會員折扣計算

實作 `calculate_loyalty_discount`，透過 AgentCore Code Interpreter 執行折扣計算。

計算時會考慮：
- 會員點數。
- 會員等級。
- 訂單金額。
- 商品類別。

另外也實作 Code Interpreter 無法使用時的 Fallback 計算路徑。

**測試案例：**

| 項目 | 結果 |
|---|---:|
| 會員等級 | Gold |
| 訂單金額 | $150 |
| 原始會員點數 | 4,250 |
| 折抵點數 | 4,000 |
| 會員等級折扣 | $11 |
| 最終金額 | $99 |
| 剩餘點數 | 349 |

若 Code Interpreter 無法使用，Fallback 路徑會只套用會員等級折扣、不折抵點數；此測試案例的最終金額為 $135。

### 4.6 Browser 整合

整合 AgentCore Browser，讓 Agent 能夠透過瀏覽器取得即時網頁資訊，而不只依賴既有知識或預先建立的知識庫。

## 5. 功能測試

本專案涵蓋六種主要客服情境：

| 測試情境 | 驗證內容 |
|---|---|
| 訂單追蹤 | 查詢訂單與物流資訊 |
| 退款處理 | 後端退款請求流程 |
| Knowledge Base（RAG） | 商品與政策資料檢索 |
| 跨 Session 記憶 | 不同 Session 之間的客戶資訊回憶 |
| 會員折扣計算 | 折扣計算與 Fallback 行為 |
| Browser | 即時網頁瀏覽能力 |

### 部分測試結果

- **退款處理：** 修正測試訂單的退款金額為 $139.99。
- **跨 Session 記憶：** 測試不同 Session 之間的客戶身分與溝通偏好回憶。
- **會員折扣計算：** 本地測試中，正常計算路徑與 Fallback 計算路徑皆通過。

以上為專案測試案例的結果，不代表正式商業環境中的準確率或可用性保證。

## 6. 工程挑戰與問題排除

在開發與部署過程中，遇到數項需要調查與排除的工程問題。

### AgentCore Runtime 與部署
- 處理 Runtime 設定與部署問題。
- 釐清舊版 Starter Toolkit 與新版 AgentCore CLI 的差異。
- 排除開發過程中的環境與套件相容性問題。

### Gateway 與工具整合
- 設定 Gateway 存取後端 Lambda 函數。
- 排查 IAM 權限與工具調用行為。
- 不只依賴 Agent 產生的文字回答，也驗證後端實際執行情況。

### 跨 Session 記憶
- 處理 Customer ID、Session ID 與 Memory Namespace。
- 調查客戶上下文在不同 Session 之間的檢索與保存方式。

### 商業邏輯可靠性
- 為會員折扣計算實作 Fallback 路徑。
- 使用本地測試驗證不同執行情境下的計算結果。

這些經驗讓我更深入理解 AI Agent 開發中，後端驗證、存取控制、狀態管理與工具整合的重要性。

## 7. 專案結構

Repository 主要包含 Agent 核心程式、設定檔、知識庫資料及 Lambda 函數。

```text
AWS-Ai_Support_Agent/
├── README.md
├── README_zh-TW.md
├── main.py
├── pyproject.toml
├── product_catalog.txt
└── lambda/
    ├── order_tracker.py
    └── refund_processor.py
```

*以上為主要元件示意，Repository 中可能還有其他輔助檔案。*

## 8. 個人實作與貢獻

本專案以 Udacity 提供的 Starter Code 與課程基礎架構為起點。

我的工作主要集中在 AI 客服代理的功能實作、AWS 服務整合，以及開發與部署流程中的問題排除。

主要實作與工程工作包含：

- 實作以 Strands 為基礎的 Agent 入口。
- 透過 MCP 整合 Gateway 工具。
- 實作 Knowledge Base 檢索功能。
- 開發跨 Session 客戶記憶處理。
- 實作會員折扣計算與 Fallback 機制。
- 整合 AgentCore Browser。
- 排除 IAM 權限、Runtime 部署與服務整合問題。
- 測試客服工作流程並驗證後端執行情況。

本專案並非完全從零開發；此處明確區分課程提供的 Starter Code 與個人實作工作。

## 9. 課程與著作權聲明

本專案為 **Udacity AWS AI Engineering Nanodegree** 課程的一部分。

專案以 Udacity 提供的 Starter Code 與學習教材為基礎，並包含個人完成的程式實作、修改與問題排除。

本專案僅供教育與作品集展示用途，並非經過正式商業環境認證的生產級客服系統。

---

## 參考文件

- [Amazon Bedrock AgentCore Documentation](https://docs.aws.amazon.com/bedrock/latest/userguide/agentcore.html)
- [Strands Agents Documentation](https://strandsagents.com/)
- [Model Context Protocol](https://modelcontextprotocol.io/)
- [AWS Lambda Documentation](https://docs.aws.amazon.com/lambda/)
