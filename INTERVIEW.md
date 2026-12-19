# 面试参考

> **说明**：本文以《奥能电源智能充电桩 Agent 平台》为背景，整理项目介绍口径、架构与核心链路、简历写法、RAG / Agent 专题问答、综合场景题与复习路径。项目整体按团队协作口径介绍，个人职责重点落在后端 Agent 编排、RAG 与业务模块开发；请结合自己的真实经历、简历内容和实际掌握程度选择使用。

---

## 1. 项目介绍：先讲清平台，再讲智能客服

### 1.1 项目背景与业务定位

奥能电源是一家做充电桩产品的企业。本项目是一个面向 C 端车主的「充电桩产品与智能充电服务平台」，把产品选型、容量测算、找桩与电价查询、故障自检与报修工单、项目案例与会话管理整合到一个 Web 平台中，并在此基础上提供 AI 智能充电助手。

项目不是单纯做一个聊天窗口，而是把「产品目录、站点电价、故障知识、报修工单」这些真实业务能力接进智能助手：AI 负责理解用户意图、调用工具查询事实、给出建议并引导下一步操作；涉及写入的业务动作（报修工单）必须经过用户确认后才落库，保证业务可控、可追溯。

一期聚焦「C 端车主服务 + 产品选型」，设备远程启停、重启、远程诊断等控制能力规划在二期。

### 1.2 平台包含哪些业务模块

| 业务模块 | 用户可以做什么 | 与智能客服的关系 |
|---|---|---|
| 产品中心 | 浏览国标/欧标/美标充电桩产品、按交流桩/直流桩/大功率柔性群充/智慧储充系统筛选、查看参数与价格 | 选型顾问通过 `query_charger_models`、`get_charger_model_detail` 查询型号，通过 `retrieve_charger_docs` 检索手册内容，前端渲染产品卡片 |
| 容量测算 | 输入变压器容量、固定负荷、充电桩功率档位、车位数等，生成变压器容量与充电桩配置方案 | 目前为独立的业务计算页面与 `/api/v1/capacity` 接口，尚未接入 Agent 工具；是二期可扩展的选型前置能力 |
| 找桩与电价 | 按城市/关键词/接口类型查充电站、查看站点下充电桩状态、查询峰平谷分时电价、按电量估算充电费用 | 找桩与计费助手通过 `search_stations`、`get_station_detail`、`get_tariff`、`estimate_charging_cost` 查询并计算，前端展示站点卡片 |
| 故障与报修 | 查故障码含义与排查建议、查询工单进度、提交故障报修工单 | 故障排查助手通过 `lookup_fault_code`、`retrieve_charger_docs` 给出排查建议，用 `prepare_fault_ticket` 生成草稿，经用户确认后由确认节点写入 `fault_tickets`，可用 `get_ticket_status` 查询进度 |
| 项目案例 / 联系我们 | 浏览充电产品、重卡、光储充、海外等分类项目案例；查看公司联系方式 | 案例与联系方式为官网展示内容；智能助手的「转人工」直接返回公司联系方式（总机、售后专线、邮箱等） |
| 会话管理 | 创建、重命名、删除会话，切换历史会话，刷新后恢复对话与待确认操作 | `chat_threads` 管理会话列表与归属；LangGraph PostgreSQL Checkpointer 保存图状态，支持多轮上下文与中断恢复 |

### 1.3 用一条用户旅程串起全貌

第一步，用户进入首页，浏览充电桩产品，按国标/欧标/美标与产品分类筛选，打开产品详情弹窗查看参数与价格；也可以在「容量测算」Tab 输入变压器容量与功率档位，生成多套配置方案；在「项目案例」Tab 浏览分类项目卡片。

第二步，用户登录后进入智能助手，提问「我家车位想装一台 7kW 的交流桩，有什么推荐」。意图路由识别为 `product_select`，选型顾问调用型号查询工具，返回推荐型号与产品卡片；用户继续追问安装条件时，助手调用知识库检索并给出带 `[Sxxxxxx]` 引用编号的回答，前端可打开引用抽屉查看原文片段。

第三步，用户接着问「杭州哪里有空闲的直流快充站，充 50 度电大概多少钱」。路由识别为 `station_service`，助手查询站点、电价并调用费用估算工具，返回分时电价明细与估算结果。

第四步，用户反馈「充电桩报 E02，充一会就跳枪」。路由进入 `fault_repair`，助手查询故障码并检索手册给出排查建议；用户同意报修后，工具生成报修草稿，图在 `ticket_confirm` 节点通过 `interrupt` 暂停并把确认信息推给前端；用户点击确认后恢复执行，工单才真正写入数据库，并返回工单卡片。

第五步，用户描述中出现「冒烟」「起火」等安全词时，路由前置安全拦截，直接返回「停止充电、远离设备、拨打 119」的安全提示并走人工兜底；用户明确要求「转人工」时，返回奥能电源公司联系方式。

这条旅程体现了平台的两个核心：**业务系统提供可靠的数据与写操作，智能助手负责理解需求、检索事实和引导用户完成操作**。

### 1.4 智能客服为什么划分多个工作流

用户说「充电桩有问题」时，可能是产品选型、找站计费、故障报修、闲聊或投诉，不同任务的工具集合、系统提示词和输出形态完全不同。如果全部塞进一个 Prompt 并绑定全部工具，模型容易选错工具、答非所问，提示词也会臃肿难维护。因此主图把对话分发给不同的工作流节点：

| 工作流 | 典型输入 | 主要职责 |
|---|---|---|
| `product_select` | 「7kW 家用交流桩推荐」「这款支持欧标吗」 | 充电桩选型顾问：型号查询、参数对比、手册与安装规范检索 |
| `station_service` | 「杭州西湖附近有快充站吗」「充 60 度电多少钱」 | 找桩与计费助手：站点查询、桩状态、分时电价、费用估算 |
| `fault_repair` | 「报 E02 故障码」「充电中断怎么排查」「我要报修」 | 故障排查与报修助手：故障码查询、手册检索、生成报修草稿、工单进度查询 |
| `ticket_confirm` | 报修草稿生成后自动进入，等待用户确认/取消 | 人机确认节点：`interrupt` 暂停，确认后落库创建工单，取消则放弃草稿 |
| `chitchat` | 「你好」「谢谢」「再见」 | 寒暄闲聊：规则匹配，直接返回简短回应 |
| `human_handoff` | 「转人工」「人工客服」、安全紧急问题 | 人工兜底：返回安全提示或公司联系方式 |
| `fallback` | 无法识别的输入、路由模型异常 | 兜底回复：引导用户说明需求 |

工作流是一个任务单元，而不是简单的「每个意图硬编码一个 Agent」；例如 `fault_repair` 内部是一个带工具循环的节点，满足条件后再条件跳转到 `ticket_confirm`，共享同一份图状态。

### 1.5 一分钟项目介绍：可直接练习的口述版

> ⚡ **回答参考：**
>
> 我参与的是一套面向 C 端车主的充电桩产品与智能充电服务平台。平台包含充电桩产品选型、充电站与分时电价查询、故障自检与报修工单、容量测算以及项目案例展示等模块，并提供 AI 智能充电助手。
>
> 后端基于 Python 3.14 + FastAPI + LangGraph，对话主图采用「意图路由 + 子工作流」结构：先把用户消息分为产品选型、找桩计费、故障报修、闲聊、转人工和兜底，再交给对应节点。每个节点内部是一个工具调用循环，模型可以调用产品查询、站点电价、故障码、知识库检索、报修草稿等 10 个工具。**涉及写操作的报修工单不会由模型直接创建**，而是先生成草稿，通过 LangGraph 的 `interrupt` 暂停等用户确认，确认后恢复执行再落库。
>
> 对话状态用 PostgreSQL Checkpointer 持久化，支持多轮上下文、刷新恢复和待确认操作。业务数据库 PostgreSQL 保存产品、站点、电价、工单等事实数据；知识库用「父子分块」：父块存 PostgreSQL，子块向量存 Milvus，检索时先向量召回子块，再回表取父块并带 `[source_id]` 引用返回，支持可选的语义重排，前端可打开引用抽屉查看原文。
>
> 接口层通过 FastAPI 的 POST SSE 推送文本、扩展卡片、确认中断和结束事件，前端用 fetch 流式读取并增量渲染。此外我还在业务模块中实现了基于 `Decimal` 的容量测算引擎，按变压器容量、固定负荷、同时系数、功率因数和多功率档位枚举生成多套配置方案。

### 1.6 三分钟项目介绍：展开重点与口述示例

**展开要点（按顺序讲）：**

1. **业务形态**：这是一个「业务系统 + AI 助手」的组合，智能助手不是独立聊天机器人，而是接入了真实业务数据和写操作的服务入口。
2. **核心架构**：前后端分离，后端为模块化单体（`agents`、`modules`、`rag`、`infra`、`core`）；Agent 编排用 LangGraph `StateGraph`，主图只做路由与条件跳转，具体业务在节点内通过绑定工具完成。
3. **两个技术亮点**：
   - **Agent 可控性**：意图路由采用「规则前置 + LLM 结构化输出 + 异常降级」，安全关键词优先拦截；报修工单通过 `interrupt` 人机确认；工具返回卡片与引用编号，要求模型基于事实回答。
   - **RAG 父子分块**：PDF 先经 MinerU 解析并规整为 Markdown，按标题层级切成父块，再切子块并拼接章节路径；子块入 Milvus，父块入 PostgreSQL；检索时按 `charger_model_id` 优先限定范围，无结果回退全局，支持 Milvus 内置 gte-rerank 重排，返回父块保证上下文完整且引用可追溯。
4. **工程细节**：SSE 用 `message`、`additional_info`、`interrupt`、`done` 四类事件，用 `yielded_count` 与 `info_key` 做增量去重；会话线程做归属校验，删除会话时同步清理 Checkpointer 线程；工具异常转为错误 JSON 交给模型解释，不中断对话。
5. **个人思考**：当前是单实例演示项目，生产化需要补充鉴权（JWT）、限流与并发控制、Token 级流式输出、混合检索与评测集、可观测性等。

**口述示例（约三分钟，可按个人语速适当精简）：**

> 这个项目的定位是充电桩企业的 C 端服务平台，除了传统官网的产品展示、容量测算和案例，还接入了智能充电助手。
>
> 架构上，前端是 Vue 3 + TypeScript + Ant Design Vue，后端是 FastAPI + LangGraph。对话入口是 `POST /api/v1/chat`，用 SSE 推送。请求进来后先校验会话线程归属，再根据是普通消息还是确认决策，分别构造 `HumanMessage` 或 `Command(resume=...)` 交给图执行。
>
> 主图起点是 `route` 节点：先做安全关键词拦截，再做寒暄和「转人工」的规则匹配，剩下的交给大模型做结构化输出，必须返回 `product_select`、`station_service`、`fault_repair` 等枚举意图；模型抛异常时降级到 `fallback`。路由结果通过 LangGraph 的 `Command(goto=...)` 直接跳转。每个业务节点内部复用同一个 `run_tool_loop`：绑定工具、最多 5 轮、每轮把工具结果作为 `ToolMessage` 回传给模型，同时把工具结果解析成产品卡片、站点卡片、来源引用等 `last_additional_info`。
>
> 比较有特点的是报修流程：模型调用 `prepare_fault_ticket` 只生成草稿，信息不足会返回缺失项；草稿就绪后条件边跳到 `ticket_confirm`，节点里 `interrupt` 暂停图执行并把确认信息通过 SSE 的 `interrupt` 事件发给前端。用户确认后前端再发一次带 `decision` 的请求，后端用 `Command(resume=decision)` 恢复，只有 `approve` 分支才用独立数据库会话创建工单。刷新页面时，历史接口会从 Checkpointer 的状态快照里读取消息、最后一次卡片和挂起的中断，所以待确认操作不会丢。
>
> 知识库方面，我做了离线入库脚本：PDF 用 MinerU 转 Markdown，先让大模型把表格和标题整理规范，再按 Markdown 标题切成父块；父块内容存 PostgreSQL，子块 500 字重叠 50 字，并把章节路径拼进子块内容，向量写入 Milvus。在线检索时先按型号过滤向量检索，取回子块后按 `parent_id` 回 PostgreSQL 取父块，返回给工具并生成 `source_id`，前端展示引用抽屉。文档重新入库时按 `document_name` 先删后插，保证幂等。
>
> 另外我写了一个容量测算引擎，纯 `Decimal` 计算，校验场景容量范围、独立/共享变压器与固定负荷的组合约束，把每档充电桩按 `功率 × 同时系数 /（效率 × 功率因数）` 折算成容量需求，再枚举可行组合并输出满容量、预留扩容、台数优先、功率优先和均衡配置等方案。

### 1.7 团队分工与个人职责表达

项目按典型小型团队分工讲解：产品/业务负责业务口径与验收；前端负责 Vue 3 页面、流式渲染与卡片展示；后端负责业务接口与数据；AI 应用开发负责 Agent、RAG、工具与流式链路。

面试时不要把所有模块都含糊地说成「我做的」，建议按「**我负责的部分 + 协作边界 + 我掌握到的程度**」来表述：

> ⚡ **表达参考：**
>
> 团队里产品和前端同事负责页面和交互，我主要负责后端 AI 应用链路：包括 LangGraph 主图与六个工作流的设计和实现、统一工具循环与 10 个业务工具的接入、RAG 离线入库与在线检索（父子分块 + Milvus + 可选重排）、PostgreSQL Checkpointer 会话持久化与 `interrupt` 报修确认流程、POST SSE 事件推送；同时我也做了容量测算的 `Decimal` 计算引擎和后端业务模块。前端我只参与了接口协议与页面联调，能讲清整体架构和调用关系，但不把前端 UI 说成个人主导。

这样既真实又能体现协作意识；如果面试官追问前端，可以讲清 SSE 解析方式、卡片与引用抽屉的数据来源、手动路由（`/`、`/capacity`、`/cases`、`/contact`、`/advisor`）和登录态保存方式即可。

---

## 2. 项目架构与核心链路

### 2.1 整体架构：前后端分离，后端模块化

```mermaid
flowchart LR
    U[用户浏览器] --> FE[Vue 3 前端<br/>产品首页 / 容量测算 / 项目案例 / 智能助手]
    FE -->|REST / POST SSE| BE[FastAPI agent-service]
    BE --> CHAT[ChatService<br/>SSE 事件转换]
    CHAT --> AG[LangGraph 主图<br/>route + 子工作流]
    AG --> LLM[DeepSeek 对话模型]
    AG --> TOOLS[工具集<br/>产品 / 站点 / 故障 / 工单 / RAG]
    TOOLS --> PG[(PostgreSQL 16<br/>业务表 + 会话 + Checkpointer + 父块)]
    TOOLS --> RAG[RAG 检索]
    RAG --> ML[(Milvus<br/>charger_kb_collection 子块向量)]
    RAG --> PG
    RAG --> EMB[Embedding / DashScope Rerank]
    DOC[充电桩知识文档<br/>data/raw/kb] --> ING[ingest_rag.py] --> ML
    ING --> PG
```

后端目录职责：

- `app/main.py`：FastAPI 入口、`lifespan` 生命周期（检查数据库 → 初始化 Checkpointer → 编译加载 Agent 图）、路由注册、全局异常处理
- `app/agents/`：意图路由、主图编排、各业务节点、统一工具循环、工具定义与卡片抽取
- `app/modules/`：业务模块（充电桩型号、站点、故障报修、容量测算、对话、会话线程）
- `app/rag/`：文档解析与入库管线、向量检索与重排、父块仓储
- `app/infra/`：数据库连接与会话工厂、Checkpointer 连接池
- `app/core/`：配置（pydantic-settings）、日志、业务异常基类

### 2.2 关键技术各自解决什么问题

| 技术领域 | 选型 | 解决什么问题 |
|---|---|---|
| Web 框架 | FastAPI + Pydantic v2 | 异步接口、参数校验、SSE 原生支持，类型清晰 |
| Agent 编排 | LangGraph `StateGraph` + `Command` | 显式图结构管理路由、条件跳转、多轮状态与中断恢复 |
| 会话持久化 | `AsyncPostgresSaver`（AsyncConnectionPool + psycopg） | 图状态、消息历史、待确认中断持久化，避免进程内内存丢失 |
| 对话模型 | DeepSeek（`init_chat_model`，关闭 thinking） | 意图识别、工具调用与回答生成；结构化输出约束路由结果 |
| 业务数据库 | PostgreSQL 16 + SQLAlchemy 2（asyncpg / psycopg） | 产品、站点、电价、工单等强一致事实数据；父块与线程表 |
| 向量数据库 | Milvus 3（+ etcd + MinIO） | 子块向量检索与元数据过滤，支持内置 Rerank Function |
| Embedding / Rerank | Ollama `qwen3-embedding:0.6b` 或 fastembed `bge-small-zh-v1.5`；DashScope `gte-rerank-v2` | 本地可运行的中文向量化兜底；可选语义重排提升 TopK 精度 |
| PDF 解析 | MinerU + LLM 规整 Prompt | 把产品手册 PDF 转为结构正确的 Markdown，保留参数与故障码 |
| 流式协议 | FastAPI `EventSourceResponse` + `ServerSentEvent` | 一次请求推送文本、卡片、中断、结束多类事件 |
| 前端 | Vue 3 + TypeScript + Ant Design Vue 4 + Vite 6 | 暗色科技风界面，首页 Tab、容量测算、项目案例、助手页 |
| 容量测算 | 纯 Python + `Decimal` + 场景配置表 | 确定性计算变压器可用容量与多档位充电桩配置方案，避免浮点误差 |
| 工程化 | uv（锁依赖）+ Docker Compose + Nginx | 环境可复现，基础设施一键启动 |

### 2.3 主 Graph 与子 Agent

主图节点与连线：

```text
START -> route
route -> product_select -> END
route -> station_service -> END
route -> fault_repair -> (条件边 after_fault_repair) -> ticket_confirm -> END
                                                   └-> END（无草稿）
route -> chitchat -> END
route -> human_handoff -> END
route -> fallback -> END
```

**主图负责「控制流」，节点内工具循环负责「业务执行」。**

- **路由节点 `route`**：`IntentRouter.route` 先做安全关键词正则拦截、寒暄正则、转人工正则，未命中再调用 DeepSeek 做结构化输出（`RouteResult{intent, reason}`）。命中规则时直接把 `AIMessage` 写入状态并 `goto=END`；否则返回 `Command(update=..., goto=result.intent)`。
- **子节点（可理解为各领域子 Agent）**：`product_select`（选型顾问）、`station_service`（找桩与计费）、`fault_repair`（故障排查与报修）都是复用 `run_tool_loop` 的节点：绑定各自工具子集 → 调模型 → 执行 `tool_calls` → 把结果作为 `ToolMessage` 回传 → 最多 5 轮 → 输出最终文本、扩展卡片；节点本身不直接访问模型 API 之外的外部系统，所有数据访问都在工具函数中。
- **状态定义 `ChargerAgentState`**：继承 `MessagesState`，额外维护 `previous_workflow`、`active_workflow`、`last_additional_info`（卡片数据）、`draft_ticket`（报修草稿）、`chitchat_count`。
- **条件跳转**：`fault_repair` 执行完后由 `after_fault_repair` 判断：状态里有 `draft_ticket` 就进 `ticket_confirm`，否则结束。

### 2.4 RAG

充电桩产品手册、安装规范、安全规范、故障处理手册等文档统一放在 `agent-service/data/raw/kb/`，支持 Markdown 与 PDF；检索能力封装为工具 `retrieve_charger_docs`，由选型顾问与故障排查节点按需调用。

#### 2.4.1 RAG 离线链路

```text
知识文档（Markdown / PDF）
  -> .md 直接读取；PDF 用 MinerU.extract 解析
  -> LLM 按固定 Prompt 规整为 Markdown（保留参数/单位/表格/故障码，不编造）
  -> MarkdownHeaderTextSplitter 按 # ## ### #### 切父块（strip_headers）
  -> 父块：UUID + 可选 charger_model_id + document_name + section_path + content -> PostgreSQL parent_chunks
  -> 父块再切子块：RecursiveCharacterTextSplitter(500, overlap 50, 按段落/换行/句号/分号/逗号递归)
  -> 子块内容前拼接 section_path 文本；metadata 带 charger_model_id、parent_id、document_name
  -> Milvus：按 document_name 先删除旧子块，再 add_documents 写入向量
  -> PostgreSQL：按 document_name 先删除旧父块，再写入新父块
```

入口脚本：`uv run python scripts/ingest_rag.py`；`RAGPipeline.ingest(model)` 按型号的 `datasheet_name` 入库，也可直接 `ingest_document(file_name, charger_model_id)`。

### 2.5 RAG 在线链路

`retrieve_charger_docs(query, k=4, charger_model_id=None)` → `ParentChunkRetriever.retrieve`：

1. 构造检索参数：`k`（最终返回数量，工具限制 1~8），`fetch_k=10`（扩大候选）；若 `RERANK_ENABLED=true`，附加 Milvus `Function`（`dashscope_semantic_ranker`，模型 `gte-rerank-v2`）做候选重排。
2. 如传入 `charger_model_id`：先带 `expr="charger_model_id == X"` 限定型号检索；若查不到父块，则回退全库检索，避免型号标注缺失导致完全无结果。
3. 从命中子块中提取 `parent_id`，用 `dict.fromkeys` 去重且保序；回 PostgreSQL `parent_chunks` 批量查询父块。
4. 工具将父块包装为 `sources`：`source_id` 为 `S` + 6 位随机十六进制、`document_name`、`section_path`、`content`；节点的 `extract_cards` 解析为 `doc_sources` 卡片，模型被要求在正文中保留 `[source_id]` 引用，前端可打开引用抽屉查看原文。

### 2.6 业务事实、知识依据和会话状态为什么分开存

| 存储位置 | 存什么 | 为什么放这里 |
|---|---|---|
| PostgreSQL 业务表 | `charger_models`、`stations`、`chargers`、`tariffs`、`fault_codes`、`fault_tickets`、`capacity_scenario_configs` | 强一致事实数据，需要事务、外键、条件筛选和审计 |
| PostgreSQL `chat_threads` + LangGraph Checkpointer 表 | 线程元数据（用户、标题、时间）与图状态（消息、工作流、卡片、报修草稿、中断） | 图执行需要完整状态恢复；线程表负责列表管理和归属校验、级联删除 |
| PostgreSQL `parent_chunks` + Milvus `charger_kb_collection` | 父块原文（PostgreSQL）与子块向量元数据（Milvus） | 向量库适合相似度检索但不适合存大段原文；关系库负责原文、事务与按 ID 回表 |

关键点：**对话状态不等于业务事实，也不等于知识依据**。用户说「我要报修」只是对话状态；真正生成工单必须写 `fault_tickets` 并产生唯一工单号；产品参数、电价也始终以数据库查询结果为准，不把对话里说过的数字当事实；手册知识则以「可检索、可回表、可引用」的方式独立存储。

### 2.7 一次流式对话的完整执行过程

1. 前端 `AdvisorPage` 发送 `POST /api/v1/chat`，请求头带 `x-user-id`，请求体包含 `thread_id`、`message`，若用户点击了确认/取消则带上 `decision`
2. FastAPI 依赖注入拿到数据库 Session 与 `app.state.agent`，构造 `ChatService`
3. `ChatService.chat_stream` 调用 `required_owner(user_id, thread_id)` 校验会话归属，不存在则抛 `ChatThreadNotFound`
4. 组装配置 `config.configurable = {thread_id, user_id}`；有 `decision` 时输入为 `Command(resume=decision)`，否则为 `{"messages": [HumanMessage(message)]}`
5. 先 `aget_state(config)` 读取执行前快照：记录初始消息数 `yielded_count` 与已有 `last_additional_info` 的指纹 `info_key`，保证只推送新增内容
6. `agent.astream(graph_input, config, stream_mode="values")` 驱动图执行：route → 工作流节点 → 工具查询数据库/知识库 → 生成回答与卡片
7. 每次状态更新时，把新增的 `AIMessage` 文本作为 `event: message` 推送；`last_additional_info` 发生变化时作为 `event: additional_info` 推送 JSON
8. 流结束后读取最终快照，若存在 `interrupts`，逐个作为 `event: interrupt` 推送（报修确认信息）
9. 最后推送 `event: done`（data 为 `END`），前端结束本次流式渲染

### 2.8 生命周期与并发隔离

**应用生命周期（`lifespan`）：**

- 启动：检查 PostgreSQL 连接 → 初始化 `AsyncPostgresSaver`（打开 Checkpointer 专用 `AsyncConnectionPool`，`min_size=1`、`max_size=5`，执行 `setup()` 建表）→ 编译并挂载 `app.state.agent`
- 关闭：`close_rag()` → `close_database()` → `close_checkpointer()`，避免连接泄漏

**请求级资源与并发隔离：**

- 每个 HTTP 请求通过 FastAPI 依赖 `get_session` 获取独立 `AsyncSession`，请求结束自动回收；工具函数内部使用 `AsyncSessionFactory()` 自行创建并关闭会话；`ticket_confirm_node` 写工单也使用独立 Session 与事务
- 所有对话请求共用同一个已编译的 `agent` 与 `checkpointer`，但状态通过 `config.configurable.thread_id` 隔离：不同 thread 的消息、工作流、草稿和中断互不影响；`user_id` 同时写进 config，工具写操作（如工单）从 config 取用户身份，不信任模型参数
- 会话接口在进入前用 `required_owner` 校验归属，避免不同用户越权读写同一线程
- 并发边界：进程内共享 LLM 客户端、Milvus 客户端与连接池；Checkpointer 连接池最大 5 个连接、SQLAlchemy 连接池按配置复用。当前是单实例部署，多实例部署时需要注意：Checkpointer 与业务库本身可共享，但限流、会话级并发锁（同一 thread 同时只允许一个请求）需要额外引入 Redis 等分布式协调；演示项目未做同线程并发写保护，生产化应补齐

---

## 3. 简历书写参考

### 3.1 项目经历完整示例

> ⚡ **示例：**
>
> **项目名称**：奥能电源智能充电桩 Agent 平台
>
> **担任角色**：Python / AI 应用开发工程师
>
> **技术栈**：Python 3.14、FastAPI、Pydantic v2、LangGraph、LangChain、PostgreSQL 16、SQLAlchemy 2、Milvus、MinerU、DeepSeek、DashScope、Vue 3、TypeScript、Docker Compose
>
> **项目描述**：面向 C 端车主的充电桩产品与智能充电服务平台，包含产品选型、容量测算、找桩与分时电价、故障自检与报修工单、项目案例展示等模块，并集成基于 LangGraph 的 AI 智能充电助手。
>
> **工作职责**：
>
> - 负责智能助手工作流设计：基于 LangGraph 构建「意图路由 + 子工作流」主图，支持产品选型、找桩计费、故障报修、闲聊、转人工与兜底六类意图，路由采用安全/寒暄/转人工规则前置 + LLM 结构化输出 + 异常降级
> - 设计并实现故障报修人机确认流程：报修工具仅生成草稿，通过 LangGraph `interrupt` 暂停并推送确认卡片，用户确认后以 `Command(resume=...)` 恢复，确认分支才写入工单，保证写操作可控
> - 实现统一的工具调用循环：支持多轮工具调用（最多 5 步）、工具异常降级、产品/站点/工单卡片抽取与去重；接入型号查询、站点电价、费用估算、故障码、工单进度等 10 个业务工具
> - 搭建充电桩知识库 RAG 管线：PDF 经 MinerU 解析并由模型规整为 Markdown，按标题层级父子分块；父块存 PostgreSQL、子块向量存 Milvus；检索支持按型号过滤优先、无结果回退全局，并接入 DashScope gte-rerank 重排，回答附带 `[source_id]` 引用并可在前端查看原文
> - 基于 PostgreSQL Checkpointer 实现会话状态持久化，支持多轮上下文、刷新后恢复历史消息、卡片与待确认操作；线程管理接口做归属校验，删除会话同步清理图状态
> - 基于 FastAPI `EventSourceResponse` 实现 POST SSE 流式对话，推送文本、扩展卡片、确认中断与结束事件，使用消息计数与卡片指纹做增量去重
> - 开发容量测算引擎：全过程 `Decimal` 精确计算，支持独立/共享变压器、固定负荷折算、最多 3 档功率配置，输出满容量、预留扩容、台数优先、功率优先、均衡配置等多方案结果
>
> **项目成果**：形成「业务数据 + 工具调用 + 人机确认 + 知识检索」闭环的智能充电助手，覆盖产品选型、找桩计费与故障报修核心场景；对话可流式展示、可中断恢复、可追溯引用来源。

### 3.2 投递 AI 应用开发岗位：建议保留的五条

1. 基于 LangGraph `StateGraph` 构建意图路由与子工作流，路由采用规则前置 + LLM 结构化输出 + 异常降级，处理安全拦截与多轮上下文
2. 设计报修工单 `interrupt` 人机确认链路：草稿工具不落库，确认后 `Command(resume=...)` 恢复并由确认节点写库，支持刷新恢复待确认操作
3. 实现 RAG 父子分块与混合存储：MinerU + Markdown 标题切分，父块存 PostgreSQL、子块存 Milvus，支持型号过滤优先与 DashScope 重排，返回可追溯 `[source_id]` 引用
4. 抽象统一工具调用循环：最多 5 步工具迭代、异常降级为工具消息、扩展卡片抽取去重，接入 10 个业务工具
5. 基于 FastAPI POST SSE 实现多事件流式协议，结合 PostgreSQL Checkpointer 完成会话持久化与历史恢复

### 3.3 专业技能示例

- 熟悉 Python 异步开发，能够使用 FastAPI、Pydantic v2、SQLAlchemy 2 构建分层业务接口，理解依赖注入、生命周期管理与异常处理
- 熟悉 LangGraph / LangChain 的图编排、工具调用、结构化输出、Checkpointer 与 `interrupt / resume` 人机协同机制
- 掌握 RAG 工程链路：PDF 解析、Markdown 结构化、父子分块、向量化、向量检索与 Rerank、引用追溯与幂等入库
- 熟悉 PostgreSQL 事务与连接池使用、Milvus 集合与元数据过滤检索，能够结合关系库与向量库做混合存储设计
- 熟悉 SSE 流式协议，能够实现多事件流式解析、增量渲染与中断状态恢复；熟悉 Docker Compose 编排基础设施
- 前端具备 Vue 3 + TypeScript + Ant Design Vue 开发能力，能独立完成页面与流式交互联调

### 3.4 把技术点写成工作成果

不要只写「使用了 LangGraph / 实现了 RAG」，要落到「解决了什么约束、产生了什么可验证结果」：

- **写成「可控写操作」**：不是「做了报修功能」，而是「将工单创建拆分为草稿生成与 `interrupt` 人工确认两阶段，模型无法直接落库，确认后才写入工单，并通过 Checkpointer 支持刷新恢复待确认」。
- **写成「事实可追溯」**：不是「接了知识库」，而是「实现父子分块 + 混合存储，子块向量检索后回表取父块，回答附带 `[source_id]` 引用，前端可展开原文，降低模型编造风险」。
- **写成「异常可降级」**：不是「调用了大模型」，而是「路由与工具链路均做了异常降级：路由失败走 `fallback`，工具异常转为错误消息交模型解释，安全关键词零延迟拦截」。
- **写成「流式可恢复」**：不是「用了 SSE」，而是「设计 `message / additional_info / interrupt / done` 四类事件 + 增量去重，刷新后由状态快照恢复消息、卡片与待确认中断」。
- **写成「确定性计算」**：容量测算不是「写了个计算器」，而是「用 `Decimal` 建模变压器可用容量与多档位充电桩折算，支持场景配置与边界校验，输出多策略方案」。

### 3.5 如何讲一项最有代表性的工作

建议选「**报修工单的 interrupt 人机确认闭环**」作为代表性工作，因为它同时体现 Agent 编排、状态持久化、流式协议和业务安全意识。按「背景 → 方案 → 细节 → 结果 → 反思」讲：

> ⚡ **回答参考：**
>
> **背景**：报修是平台里少有的写操作，直接让模型调工具落库有两个风险：信息不全就建单、模型误判用户意图产生脏数据，而且报修需要多轮补充信息，普通的一次性函数调用很难在中途停下来等用户确认。
>
> **方案**：我把「准备信息」和「提交工单」拆开。`prepare_fault_ticket` 只是纯函数，信息不齐返回缺失项让模型追问，信息齐全生成草稿存入图状态；然后用 LangGraph 的条件边跳到独立节点 `ticket_confirm`，在节点里调用 `interrupt()` 暂停图，把待确认信息通过 SSE 的 `interrupt` 事件推给前端。
>
> **细节**：用户确认后，前端再次请求对话接口并带 `decision`，后端用 `Command(resume=decision)` 恢复执行；恢复时 LangGraph 会重新进入 `ticket_confirm_node`，`interrupt()` 直接返回决策值，所以我把所有写库逻辑都放在 `interrupt()` 之后，`approve` 分支才用独立数据库会话创建工单，工单号由服务端生成。因为整张图接了 PostgreSQL Checkpointer，刷新页面时历史接口能读回状态快照里的消息、卡片和挂起中断，确认卡片可以恢复展示。
>
> **结果**：模型无法绕过用户直接创建工单；取消也不会留下脏数据；多轮追问和确认在同一线程里连续完成，断线刷新还能接着确认。
>
> **反思**：目前依赖用户点确认后只提交一次，生产上还应加幂等键和同线程并发锁；另外 `interrupt` 恢复会重跑节点前半段，所以节点内任何在 `interrupt` 之前的代码都要保证无副作用，这也是我后来 review 时重点检查的点。

---

## 4. RAG 专题面试题与参考答案

### 4.1 为什么充电桩手册问答选择 RAG，而不是直接问大模型？

> ⚡ **回答参考：**
>
> 充电桩手册里有大量具体型号参数、安装规范、故障码对照和安全条款，属于企业私有、强事实、需要及时更新的知识。大模型训练语料里不可能准确包含这些内容，直接问会编造参数或给出过时的安装要求。
>
> RAG 的做法是把手册整理成可检索的知识块，用户提问时先检索出相关原文，再把原文作为依据交给模型回答，并保留引用编号。这样答案可依据、可追溯、可更新——手册改版后重新入库即可，不需要微调模型；成本也比微调低得多。反过来，闲聊、意图判断这类不需要外部知识的部分仍直接用模型或规则完成。

### 4.2 请完整介绍一次手册问答的数据流。

> ⚡ **回答参考：**
>
> 以用户问「这款桩的安装接线有什么要求」为例：
>
> 1. 主图 `route` 把问题识别为 `product_select`，选型顾问节点的系统提示词要求查询安装规范时必须调用 `retrieve_charger_docs`；
> 2. 模型输出 `tool_calls`，`run_tool_loop` 在服务端执行检索工具；
> 3. 检索器把 query 向量化，在 Milvus 子块集合中做相似度检索：`k=4`、`fetch_k=10`，按配置可选附加 DashScope `gte-rerank` 重排；如果调用方传了 `charger_model_id`，先在型号范围内过滤检索，无结果回退全库；
> 4. 从命中子块的 metadata 取 `parent_id`，去重保序后回 PostgreSQL `parent_chunks` 查父块原文；
> 5. 工具把父块包装成 `sources`（含 `source_id`、文档名、章节路径、原文），作为 `ToolMessage` 回传给模型；同时 `extract_cards` 抽成 `doc_sources` 卡片写入状态 `last_additional_info`；
> 6. 模型基于这些原文生成回答，正文里保留 `[Sxxxxxx]` 引用编号；
> 7. `ChatService` 在状态更新时把文本作为 `event: message`、把引用卡片作为 `event: additional_info` 推给前端；前端在助手消息下方展示引用列表，点击打开引用抽屉查看原文片段。

### 4.3 为什么用 MinerU 解析 PDF，解析完为什么还要优化 Markdown？

> ⚡ **回答参考：**
>
> 产品手册是 PDF，里面有跨页表格、参数表、故障码对照表、图示和图注，普通文本提取会把表格结构打乱、标题层级丢失。MinerU 对 PDF 版面解析效果更好，能输出带标题和表格结构的 Markdown。
>
> 但 MinerU 的结果仍可能出现表格错乱、标题层级不规范的问题，而后续父子分块依赖 Markdown 标题层级，表格内容也是问答关键依据。所以入库前会调用一次大模型，用固定 Prompt 规整：标题从一级开始逐层递进、目录和文档名不计入标题、保留所有参数、单位、表格和故障码对应关系、不得修改或编造数值，只输出 Markdown 正文。这一步的目的不是「让模型改写知识」，而是把它整理成可稳定切分和检索的结构。

### 4.4 为什么不直接固定长度切分，而要父子块？

> ⚡ **回答参考：**
>
> 手册的一节内容通常较长，直接按固定长度切会让一个参数表被切碎、一个故障码的「现象—原因—处理」分到不同块，语义被稀释，检索命中率下降；而且只靠固定大小没有章节边界，模型很难知道这块内容属于哪一节。
>
> 父子块的做法是：先按 Markdown 标题层级切出语义完整、篇幅较长的父块；再从父块切出 500 字、重叠 50 字的子块用于向量检索。检索时用子块的细粒度向量命中，但返回相邻语义完整的父块。这样**检索精度靠子块、上下文完整性靠父块**，也便于引用时展示完整的章节内容。

### 4.5 父块、子块具体存哪些字段？为什么手动生成父块 ID？

> 💡 **可能追问**：子块主键谁生成？重新入库时怎么避免重复？
>
> ⚡ **回答参考：**
>
> 父块存 PostgreSQL `parent_chunks`：`id`（UUID）、`charger_model_id`（可空，按型号入库时填写）、`document_name`、`section_path`（标题路径数组）、`content`（该节原文）。
>
> 子块存 Milvus：向量 + `page_content`（章节路径前缀 + 子块正文）+ metadata，包含 `parent_id`、`charger_model_id`（空时写 0）、`document_name`；子块主键由 LangChain Milvus 写入时自动生成。
>
> 手动生成父块 UUID 的原因是：切分阶段要先构建父块对象，再把 `parent_id` 写进子块 metadata，不能依赖数据库自增回填；UUID 在入库前就确定，且重入库时可以按文档整体替换，不会出现父子关联错乱。幂等上，Milvus 按 `document_name` 先删子块，PostgreSQL 事务内按 `document_name` 先删父块再插入新父块。

### 4.6 为什么给子块添加 section_path？它和 charger_model_id 有什么区别？

> ⚡ **回答参考：**
>
> `section_path` 是文档内部的章节路径，比如「手册 → 安装与接线 → 安全要求」。把它拼到子块正文前，可以让子块自身带有上下文，命中一句「必须先断电」时模型能看到它属于哪一节，减少脱离语境理解；同时引用展示时也能给出章节位置。
>
> 两者作用不同：`section_path` 是**文档内容结构**，用于增强语义和定位；`charger_model_id` 是**业务外键**，用于限定检索范围（比如确定用户问的是某个型号时只在它的文档里搜）。一个型号可能对应多份文档，不同型号也可能有同名章节，所以不能互相替代。

### 4.7 稠密检索和 BM25 在这个项目中分别解决什么问题？

> ⚡ **回答参考：**
>
> 要如实区分「当前实现」和「可扩展方向」：目前项目主线使用的是**稠密向量检索 + 可选 Rerank**，`asimilarity_search` 召回子块，开启重排时用 DashScope `gte-rerank-v2` 精排，尚未接入 BM25。
>
> 稠密检索解决语义匹配：用户说「充一会就跳枪」也能匹配到「充电中断」「枪温过高」这类表述不同但意思接近的内容。BM25 解决精确字面匹配：像型号编码 `ANDCQ-800TL2`、故障码 `E02`、标准号 `GB/T` 这类符号，向量模型容易弱化或混淆，关键词检索更稳。充电桩手册场景确实存在大量故障码和型号编码，所以后续可以引入 BM25 做混合召回，再融合重排；面试时应说明这是规划项，而不是已实现能力。

### 4.8 混合检索的结果怎么融合？RRF、加权、模型重排有什么差别？

> ⚡ **回答参考：**
>
> 常见融合方式有三种：**RRF（倒数排名融合）** 按 `Σ 1/(k + rank)` 汇总多路排名，只看名次不看原始分数，天然兼容不同检索器分数量纲，参数少、稳健；**加权融合**需要先归一化分数（如 min-max 或 z-score）再加权求和，能表达业务偏好，但权重和归一化方式需要调参；**模型重排**则是把查询与候选文本逐对交给交叉编码器或重排模型打分，精度最高但延迟和成本也最高，所以一般放在召回之后对少量候选（如 `fetch_k=10`）做精排。
>
> 在项目语境里，如果未来加 BM25，可以先用 RRF 或加权把向量候选和关键词候选融合成 TopN，再交给 `gte-rerank` 精排。当前项目直接是「向量召回 → 可选 Rerank」，链路更短，便于控制延迟。

### 4.9 Embedding 和 Reranker 的原理与职责有什么不同？

> ⚡ **回答参考：**
>
> Embedding 属于双塔（bi-encoder）思路：查询和文档分别独立编码成向量，用向量距离衡量相关性。文档向量可以离线建索引，在线只算查询向量，速度快，适合从全库粗召回；缺点是查询和文档没有在编码阶段交互，细粒度语义容易丢。
>
> Reranker 通常基于交叉编码器（cross-encoder），把查询和候选文档拼接后一起送入模型打分，能建模词级交互，判断更准，但每个候选都要单独前向计算，成本高，只适合对 TopK 候选重排。
>
> 项目里 Embedding 可配置 Ollama `qwen3-embedding:0.6b`，本地兜底 fastembed `bge-small-zh-v1.5`；Rerank 通过 Milvus 的 `Function(RERANK)` 调用 DashScope `gte-rerank-v2`，由 `RERANK_ENABLED` 开关控制。

### 4.10 top_k 和 fetch_k 怎么选？返回 5 个子块就一定有 5 个父块吗？

> ⚡ **回答参考：**
>
> `fetch_k` 是召回阶段候选数量，`k` 是最终返回数量。有重排时一般 `fetch_k` 要大于 `k`，给重排留候选空间，项目固定 `fetch_k=10`，工具层把 `k` 限制在 1~8，默认 4。`fetch_k` 太小重排没得选，太大则增加向量检索和重排开销；可以结合日志里的延迟和命中率调参。
>
> 返回的子块数量不等于父块数量：多个子块可能来自同一个父块（尤其是长章节切出多块时），回查父块时会按 `parent_id` 去重，所以 5 个子块可能只对应 2~3 个父块；另外如果 `parent_id` 在 PostgreSQL 中查不到（入库不一致），也会少于子块数。

### 4.11 为什么先按 charger_model_id 过滤，不能检索后再检查吗？

> ⚡ **回答参考：**
>
> 先在向量检索时用 `expr="charger_model_id == X"` 过滤，可以避免其他型号的相似内容挤占候选名额，召回数量稳定，也不会浪费重排资源；如果先全库检索再按型号筛选，很可能 TopK 里大部分是其他型号内容，筛完不够 `k` 条，召回率下降。
>
> 但项目也做了兜底：如果按型号过滤后没有查到父块，会回退到全库检索，因为某些文档入库时可能没有标注型号，或者通用安全规范不绑定具体型号。这样既优先保证型号相关，又避免完全查不到。

### 4.12 回查父块为什么要去重和重新排序？

> ⚡ **回答参考：**
>
> 去重是因为多个子块可能共享同一个 `parent_id`，如果直接按子块逐个回查，同一段父块会重复出现，既浪费上下文窗口又干扰模型判断。项目里用 `dict.fromkeys(parent_ids)` 在保序的前提下按 `parent_id` 去重。
>
> 重新排序是为了保留检索相关性顺序：`in` 查询或字典映射拿到的父块顺序不保证等于召回/重排顺序，所以先按命中的 `parent_id` 顺序去重，再用 `{str(parent.id): parent}` 映射回原顺序返回。这样前面的父块就是相关性最高的内容。

### 4.13 Agentic RAG 和固定检索链有什么区别，为什么本项目这样选？

> ⚡ **回答参考：**
>
> 固定检索链是「用户问题 → 检索 → 拼上下文 → 生成」的固定流程；Agentic RAG 把检索当作 Agent 可自主规划的工具，模型可以决定要不要检索、改写查询、多次检索、换个角度补查，甚至先查数据库再查手册，强调多步推理和自适应。
>
> 本项目是「**固定内部链路的工具化调用**」：检索函数内部是确定的向量检索 + 回表，但**是否调用、传什么查询、要不要带型号**由模型决定，所以已经具备一定 agentic 特性。这样选的原因是延迟可控、行为可预期、容易排查，适合手册问答这种单跳为主的场景；对于「对比两个型号的安装要求」这类需要多次查询的问题，模型也可以在工具循环中多次调用检索。更进一步的查询改写、多跳规划和自反思可以作为优化方向。

### 4.14 引用溯源如何保证正文和前端来源一致？

> ⚡ **回答参考：**
>
> `source_id` 在检索工具层统一生成：工具把检索到的父块转成 `sources` 列表（`S`+6 位随机），这个列表既作为 `ToolMessage` 交给模型，也被 `extract_cards` 直接解析成前端 `doc_sources` 卡片。正文引用和前端来源卡片来自同一份工具结果，所以原则上编号和内容是一一对应的。
>
> 风险在于模型可能在正文里写错、漏写 `source_id`，或者多写不存在的编号。因此提示词明确要求保留返回的 `[source_id]` 引用编号；前端可按卡片里的 `source_id` 做展示，必要时校验正文引用是否都在来源列表中；更严格的做法是在后端生成回答后做引用校验或由程序拼接引用脚注。当前演示版依赖提示词和同源数据，属于可接受的简化，生产上应加程序化校验。

### 4.15 刷新页面后引用为什么还能展示？SSE 事件不是已经发送了吗？

> ⚡ **回答参考：**
>
> SSE 事件是瞬时传输通道，刷新后确实收不到了；能恢复是因为引用信息同时保存在图状态 `last_additional_info` 里，而图状态通过 PostgreSQL Checkpointer 按 `thread_id` 持久化。
>
> 刷新页面时前端调用会话历史接口，后端 `ChatThreadService.get_chat_history` 用 `agent.aget_state(config)` 读取状态快照，把 `messages` 映射成历史消息，把 `last_additional_info` 挂到最后一条 assistant 消息上，并把挂起的 `interrupts` 一并返回。前端据此重新渲染消息、引用列表/抽屉与待确认卡片。因此不是把 SSE 事件补发一遍，而是从状态快照重建 UI。

### 4.16 如何判断 RAG 效果，出了错误从哪里排查？

> ⚡ **回答参考：**
>
> 评估分两层：**检索层**准备一批「问题 → 正确文档/章节」的评测集，看 Recall@k、命中率、MRR，并对比开/关 Rerank；**生成层**看答案要点覆盖率、是否忠实于检索内容（faithfulness）、引用是否正确对应来源。线上可以收集用户反馈、无结果率、引用打开率和人工抽检。
>
> 排查按链路分段定位：先看问题是否被路由到了 `product_select` 并调用了检索工具；再看查询向量与 Embedding 配置、`charger_model_id` 过滤是否误限、`fetch_k/k` 和 Rerank 开关；然后看子块命中内容是否包含正确章节，判断是解析/Markdown 规整/分块问题还是父子回表问题；最后看模型是否忽略了工具原文或引用编号写错。项目的工具返回和父块内容都能从日志和状态快照里还原，定位比较直接。

---

## 5. Agent 专题面试题与参考答案

### 5.1 已经有 LangChain create_agent，为什么还要 LangGraph？

> ⚡ **回答参考：**
>
> `create_agent` 适合「一个 Agent + 一组工具」的通用循环，但这个项目需要的是：先按意图把请求分发到不同工具集与提示词的子流程，其中报修流程还要在生成草稿后**暂停等用户确认再恢复**，并且整张图的状态要能持久化和按线程恢复。
>
> LangGraph 的 `StateGraph`、`Command`、条件边、`interrupt` 与 Checkpointer 正好覆盖这些需求：路由与分支是显式的，不需要把所有工具和规则塞进一个 Agent；中断恢复是框架能力，不用自己维护「暂停任务表」；状态 schema 也便于在历史接口里按字段恢复。节点内部依然可以复用 LangChain 的模型绑定工具、消息类型等能力，两者不是互斥关系。

### 5.2 为什么不把所有工具交给一个大 Agent？

> ⚡ **回答参考：**
>
> 一是工具选择准确率：把 10 个工具（选型、站点、电价、故障码、报修、工单、检索）全给一个 Agent，模型在「充不上电」这类模糊描述下容易混用报修和找桩工具；按业务域拆分后每个节点的工具 3~4 个、提示词更聚焦。二是权限与安全边界：报修涉及写操作，需要特殊处理（草稿、确认节点），独立流程更清晰。三是提示词和维护成本：各领域规则（电价必须用工具、手册必须保留引用）彼此独立，改一个域不影响其他域。四是可观测与扩展：新增业务只需加节点和路由分支，不膨胀单条 Prompt。

### 5.3 意图识别如何实现，为什么要结合上一轮状态？

> ⚡ **回答参考：**
>
> 路由节点采用规则前置 + LLM 结构化输出：安全关键词直接拦截并返回安全提示；寒暄与「转人工」用正则短路；其余交给 DeepSeek，通过 `with_structured_output(RouteResult)` 输出枚举 `intent` 和 `reason`，失败降级 `fallback`。
>
> 结合上一轮状态是因为多轮对话里很多输入是省略句，比如上一轮在推荐 7kW 交流桩，这一轮用户只问「那它支持三相电吗」或「帮我报修吧」。路由时把 `previous_workflow` 和最近一条可展示的 AI 回复拼成 `context` 传给路由模型，模型才知道「它」指产品和当前流程，从而进入正确工作流。当前只传了前一轮工作流和上一条 AI 文本，后续可以把最近几轮摘要和已推荐型号 ID 也放进上下文，进一步降低误判。

### 5.4 active_workflow 和 previous_workflow 为什么要区分？

> ⚡ **回答参考：**
>
> `active_workflow` 表示本轮要进入或刚执行完的工作流，路由一开始就会更新它；`previous_workflow` 用来保存上一轮的工作流。路由时先把旧的 `active_workflow` 写到 `previous_workflow` 再更新 `active_workflow`，这样下一轮路由拿到的是「上一轮是什么流程」，而不是被本轮覆盖后的值。
>
> 它们也是状态可观测性的一部分：排查一轮对话时能看出用户是否发生了跨流程切换（比如从选型突然问报修）；如果后续做多轮槽位或「继续刚才的选型」功能，`previous_workflow` 也能用于判断上下文延续。`chitchat_count` 同理保留在状态里，便于后续做闲聊次数限制或统计。

### 5.5 State、Context、config 和 app.state 有什么区别？

> ⚡ **回答参考：**
>
> - **State（`ChargerAgentState`）**：图运行时的业务状态，随每一步更新并持久化到 Checkpointer，比如消息、工作流、卡片、报修草稿。
> - **Context / 消息上下文**：模型调用时实际看到的上下文（系统提示词、最近 20 条消息、`context` 字符串），是从 State 抽取后传给模型的局部输入，不等于全部状态。
> - **config（`RunnableConfig.configurable`）**：运行时传入的调用配置，项目里放 `thread_id` 和 `user_id`；LangGraph 用 `thread_id` 定位 Checkpointer 里的线程状态，节点/工具从 config 读取 `user_id` 做归属与写操作，它不进入模型提示词。
> - **`app.state`**：FastAPI 应用级状态，项目里挂启动时编译好的 `agent` 实例，整个应用生命周期共享；它不存单次会话数据。

### 5.6 Reducer 的作用是什么？状态里哪些字段需要它？

> 💡 **可能追问**：为什么卡片不直接追加，而是每轮覆盖？
>
> ⚡ **回答参考：**
>
> Reducer 决定同一个状态字段在多次节点更新时如何合并。LangGraph 的 `MessagesState` 已经为 `messages` 定义了 `add_messages` reducer，所以新消息会追加/合并，而不是简单覆盖；其他字段如果不声明 reducer，默认是「后写覆盖」。
>
> 我们状态里 `active_workflow`、`previous_workflow`、`last_additional_info`、`draft_ticket`、`chitchat_count` 都是 LatestValue 语义：卡片字段故意用覆盖而不是追加，因为每次回复只展示本轮产生的卡片，历史卡片通过完整消息历史 + 状态快照恢复，避免卡片的旧数据不断累积；报修草稿在路由时会显式清空为 `None`，也依赖覆盖语义。如果未来希望跨轮累积卡片，可以用 `Annotated[list[dict], operator.add]` 之类的 reducer 并配合去重。

### 5.7 主图和子图如何共享状态？闲聊次数会串到别的会话吗？

> ⚡ **回答参考：**
>
> 当前项目没有拆独立子图：所有工作流节点都定义在同一张 `StateGraph` 里，共享同一个 `ChargerAgentState` 和同一份 Checkpointer 状态，节点返回的 dict 直接更新对应字段。如果后续把某个工作流抽成子图，需要为子图定义输入输出 schema 并在父节点里显式映射字段，只传递与返回值，避免隐式耦合。
>
> 不会串会话：Checkpointer 按 `configurable.thread_id` 隔离存储，每个线程有独立的状态快照；`chat_threads` 又按 `user_id` 校验归属。不同会话即使使用同一个 `agent` 实例和同一进程，状态也是分开的；同一会话中不同轮次的 `chitchat_count` 等字段才会共享。

### 5.8 工具调用到底是谁执行，模型会直接访问数据库吗？

> ⚡ **回答参考：**
>
> 模型只负责根据提示词和工具 schema 输出 `tool_calls`（工具名 + JSON 参数），不接触数据库，也不接触密钥。真正执行是在后端 `run_tool_loop` 里：遍历 `tool_calls`，从 `TOOL_REGISTRY` 取 LangChain tool 并 `await tool.ainvoke(args)`；工具内部用 `AsyncSessionFactory` 开数据库会话查 PostgreSQL，或调检索器查 Milvus，再把结果 JSON 化后包装成 `ToolMessage` 回传给模型。
>
> 这样做的边界清晰：模型只能调用声明过的工具，参数经由工具内校验和业务层处理；数据库凭据、SQL 逻辑都在服务端；工具异常会被捕获并返回错误 JSON 给模型解释，不会暴露堆栈给模型或让整条对话崩溃。

### 5.9 候选筛选为什么不让模型从全部产品里自己选？

> ⚡ **回答参考：**
>
> 平台有 52 款产品，每款参数字段很多，把全量产品塞进上下文既浪费 Token，又会让模型凭记忆比较而漏选、算错或编造。更合理的做法是「结构化筛选 + 模型在候选内推荐」：`query_charger_models` 在数据库层按分类、接口、功率区间、使用场景、关键词做条件筛选并限制返回数量（最多 10 条），模型基于候选列表做对比、总结和追问；详情才用 `get_charger_model_detail` 精确查询。
>
> 这和容量测算的思路一致：能用确定性算法和数据库条件完成的，不交给模型猜。模型擅长理解需求、组织表达和决定下一步调用哪个工具，不擅长全量比对和精确计算。

### 5.10 如何防止 Agent 伪造产品、金额或保存错误数据？

> ⚡ **回答参考：**
>
> 从四层防范：
>
> 1. **事实以工具为准**：提示词明确要求产品参数、站点、电价、故障码、工单状态必须来自工具结果，不得编造；知识问答要求保留 `[source_id]`。
> 2. **结构化展示**：产品、站点、工单卡片由后端 `extract_cards` 直接解析工具 JSON 生成，前端展示的是真实数据，不依赖模型复述；费用估算由 `estimate_charging_cost` 计算并返回明细。
> 3. **写操作受控**：报修只能用 `prepare_fault_ticket` 生成草稿，必须走 `ticket_confirm` 的 `interrupt` 用户确认，`approve` 后才落库，工单号由服务端生成；确认前清掉路由里上一次遗留的 `draft_ticket`，避免串单。
> 4. **异常与边界**：工具异常返回错误 JSON、循环限制 5 步、路由异常降级；工具参数在业务层校验（如电量必须大于 0、故障现象至少 2 字）。生产上还可以增加答案与工具结果的一致性校验和前端引用编号校验。

### 5.11 报修工单为什么要用 interrupt，而不是让 AI 问一句「确认吗」？

> ⚡ **回答参考：**
>
> 让 AI 在文本里问「确认吗」只是对话层面的约定：用户回复「确认」后又是一次普通消息，模型需要靠上下文判断这是确认，可能理解错；而且如果模型在问的同时就调了写工具，脏数据已经产生，没有可靠的后端闸门。
>
> `interrupt` 是框架级暂停：流程停在确认节点，状态被持久化，前端能拿到结构化确认信息（站点、桩编号、故障码、现象、操作按钮）；只有用户提交明确决策，后端才用 `Command(resume=...)` 恢复，并在节点代码里只对 `approve` 执行建单。这样确认是**可验证的状态迁移**，不依赖模型「自觉」，刷新页面也能恢复待确认操作，取消和确认都可追踪。

### 5.12 interrupt 恢复后代码会从暂停行继续吗？写操作放哪里？

> ⚡ **回答参考：**
>
> 不是保留调用栈原地继续。LangGraph 恢复时会从暂停的节点重新执行 `ticket_confirm_node` 函数，从头执行到 `interrupt()` 调用处，此时 `interrupt()` 直接返回恢复时传入的 decision，然后继续往下执行。这也意味着 `interrupt()` 之前的代码会重跑，所以前面不能放有副作用的写操作。
>
> 项目里 `ticket_confirm_node` 在 `interrupt` 之前只做了读取 `draft_ticket` 和拼接确认文案；真正的建单逻辑放在 `interrupt()` 之后的 `approve` 分支，并开独立数据库会话与事务。这样即使重跑前半段也不会重复写库；接口层在收到 `decision` 时构造 `Command(resume=decision)` 进入恢复流程。生产上还会增加幂等键，防止重复确认或前端重复提交导致重复建单。

### 5.13 Checkpointer 与 chat_thread 表有什么区别？

> ⚡ **回答参考：**
>
> `chat_threads` 是业务表，存线程 id、`user_id`、标题、创建/更新时间，用于会话列表展示、重命名、归属校验和删除，是用户能看到的「会话元数据」。Checkpointer 自动创建的表（如 `checkpoints`、`checkpoint_blobs`、`checkpoint_writes`）存的是 LangGraph 的状态快照、消息、工作流、卡片、报修草稿和中断，用于图在任意一轮的恢复，是框架级的「执行状态」。
>
> 两者通过 `thread_id` 关联：创建会话时生成 thread id；发起对话时先查业务表确认线程存在且属于当前用户，再以同一个 id 作为 `configurable.thread_id` 驱动图；删除会话时先调用 `checkpointer.adelete_thread(id)` 清理图状态，再删除业务记录，避免残留孤儿状态。

### 5.14 会话持久化为什么使用 PostgreSQL，而不是进程内存？

> ⚡ **回答参考：**
>
> 进程内存（如 `MemorySaver` 或普通字典）在服务重启、进程崩溃或多实例部署时会丢失，而对话历史、报修草稿和待确认中断都需要跨请求、跨重启保留；多实例时请求可能落到不同进程，内存状态也无法共享。
>
> PostgreSQL Checkpointer 把每轮状态增量写入数据库，天然支持按 `thread_id` 恢复、多请求共享，并且项目本身已经依赖 PostgreSQL 存业务数据，不需要额外引入存储组件；连接池独立配置（`AsyncConnectionPool` + `psycopg`），与 SQLAlchemy 的 asyncpg 业务连接分开，避免相互影响。

### 5.15 SSE 怎么对接 Agent，为什么不把完整 Graph 事件发给前端？

> ⚡ **回答参考：**
>
> `ChatService.chat_stream` 调用 `agent.astream(..., stream_mode="values")` 消费图的状态更新，在每次状态变化时提取对用户有意义的信息，转成 `ServerSentEvent`：新增 AI 文本 → `message`，卡片变化 → `additional_info`，流结束后存在中断 → `interrupt`，最后 → `done`。前端用 fetch 读取流并解析事件。
>
> 不把完整 Graph 事件直接透传的原因是：图事件里包含 `ToolMessage`、中间状态、内部字段（`draft_ticket`、`previous_workflow`）甚至提示词相关信息，直接暴露既泄内部实现又让前端耦合框架细节；而且前端只需要「文本、卡片、是否待确认」这几类语义。由 `ChatService` 做一层事件转换，前端协议稳定、与 LangGraph 版本解耦。

### 5.16 文本、工具卡片事件和中断消息如何避免丢失或错绑？

> ⚡ **回答参考：**
>
> 单次请求内，生成器按状态更新的顺序依次 `yield`，顺序由服务端保证；防重复上，`yielded_count` 记录已推送的消息下标，只推新增 `AIMessage`，`info_key` 对 `last_additional_info` 做 JSON 指纹，只有变化才推卡片。中断在流末尾统一从最终快照读取，不依赖文本事件里夹带。刷新或断线时，不靠重放瞬时事件，而是走历史接口从 Checkpointer 快照恢复消息、最后一张卡片和挂起中断。
>
> 避免错绑：状态按 `thread_id` 隔离，请求进入前校验线程归属，消息与卡片只归属当前线程；卡片数据来自本线程状态里的 `last_additional_info`，并在历史接口中挂到最后一条 assistant 消息上。需要注意的边界是同一线程并发发起两个请求可能交错写状态，演示版未加同线程互斥锁，生产化应使用 Redis 锁或队列保证单线程串行处理。

---

## 6. 综合场景题：把 RAG、Agent 与平台业务串起来

### 6.1 用户说「预算两万，给我推荐」，Agent 应该如何处理？

> ⚡ **回答参考：**
>
> 首先路由到 `product_select`，但选型顾问不应立刻给出一个型号：系统提示词要求先了解使用场景（家用/商用/公共场站）、供电条件、车型接口、功率需求等关键信息，避免只按价格推荐错产品。
>
> 合理动作是：模型先追问最关键的一两个信息（比如家用还是商用、单相还是三相）；拿到条件后调用 `query_charger_models` 按场景、功率、接口筛选候选，再从返回的真实字段里比较价格，选出预算内的型号并结合 `get_charger_model_detail` 展示参数卡片。需要注意的是，当前工具支持分类、接口、功率区间、场景和关键词筛选，没有独立的 `price_max` 参数，所以价格筛选主要在候选内由模型结合工具数据比较；如果要提升稳定性和准确性，应给工具增加价格区间条件或在数据库层做预算过滤，而不是让模型凭印象判断「两万内」。

### 6.2 用户说「这款和刚才那款，接口和安装条件有什么区别？」

> ⚡ **回答参考：**
>
> 这是典型依赖多轮上下文的对比问题。路由阶段会带上 `previous_workflow` 和上一条 AI 回复，模型能判断仍在 `product_select`；执行阶段模型需要知道「这款」和「刚才那款」的型号 ID，才能调用 `get_charger_model_detail` 做参数对比，并调用 `retrieve_charger_docs` 查安装规范，回答中保留 `[source_id]` 引用。
>
> 潜在风险是：型号 ID 往往在上一条回复的产品卡片 `last_additional_info` 里，而不一定出现在 AI 文本中；如果只把上一条文本给模型，它可能找不到 ID。当前版本可能需要模型结合历史文本或向用户确认型号；改进方向是把最近一次的产品卡片 ID 列表注入路由/节点上下文，或提供「按名称查型号」工具，保证指代解析稳定。

### 6.3 用户从方案咨询突然问「我的报修工单到哪一步了？」

> ⚡ **回答参考：**
>
> 路由节点要识别这是跨工作流切换：`previous_workflow` 是 `product_select`，但本轮意图应判为 `fault_repair`，因为「工单进度」属于报修域。路由结果会更新 `active_workflow` 并清掉上一轮遗留的 `last_additional_info` 和 `draft_ticket`，避免旧卡片或旧草稿污染。
>
> 进入 `fault_repair` 后，查询工单进度必须调用 `get_ticket_status(ticket_no)`，不能由模型猜测状态。如果用户没有提供工单号，正确做法是向用户追问工单号；当前工具只支持按工单号查询，尚不支持列出当前用户全部工单，这可以作为改进点（按 `user_id` 查最近工单列表，再让用户选择）。模型不能拿上一轮产品选型的上下文去编造报修状态。

### 6.4 模型说「报修工单已经提交」，但工单列表没有记录，如何定位？

> ⚡ **回答参考：**
>
> 按链路排查，重点看「是不是真的走了确认节点」：
>
> 1. 查看对话状态/日志：`fault_repair` 是否生成了 `draft_ticket`？流里是否出现 `interrupt` 事件？如果只是模型回复了「已提交」但状态里没有中断、没有 `ticket_confirm` 写入，说明是模型幻觉声称成功；
> 2. 检查提示词约束：`fault_repair` 明确要求「调用 `prepare_fault_ticket` 后只能请用户确认，不要声称工单已创建」，但模型仍可能偶发违反，需要检查回复文本和是否有 `tickets` 卡片；
> 3. 如果确实走了确认：前端是否发送了 `decision: {"action":"approve"}`？`ticket_confirm_node` 是否进入 `approve` 分支？建单 Session 是否抛异常并回滚？日志里 `用户确认创建报修工单: {ticket_no}` 是否出现？
> 4. 若建单成功但列表查不到，检查查询接口是否按当前 `user_id` 过滤、工单号/用户是否一致、事务是否提交。
>
> 修复方向：以节点/工具结果为准生成成功话术——只有 `ticket_confirm_node` 真正返回工单对象后才回复「已提交」并带工单卡片；可以加一层输出校验，模型文本声称提交成功但状态里没有新工单时拒绝发送或改写。

### 6.5 检索命中了「漏电保护」章节，却把「必须先断电」答成了「可以直接带电检查」，怎么分析？

> ⚡ **回答参考：**
>
> 第一步先判断检索是否真的正确：打开命中的父块原文，确认原文里写的是「必须先断电」，并检查 PDF 解析或 Markdown 规整时是否把否定词、步骤顺序或表格内容弄错；如果原文本身解析错了，问题在离线入库解析/分块。
>
> 第二步，原文正确但回答相反，属于生成层问题：可能是子块缺失上下文导致模型误读、提示词对安全规范约束不足、模型幻觉或忽略原文。排查时对比传给模型的完整父块与输出，检查是否命中了别的相似章节、父块是否完整、引用编号是否对应。改进上：安全相关内容强化提示词（只能依据原文逐字说明步骤，禁止改写否定条件）、提高引用校验、必要时对安全条目做结构化展示或二次校验；此外安全关键词（如「漏电」）在路由层本来就有前置拦截，命中时应优先走安全提示而不是让模型自由发挥，这里也说明多层安全设计的重要性。

### 6.6 服务重启后还能聊天，为什么这不等于是所有任务都自动恢复？

> ⚡ **回答参考：**
>
> 重启后能继续聊天，是因为消息、工作流、卡片和挂起中断在 PostgreSQL Checkpointer 里，历史接口可以按 `thread_id` 读回；但「状态持久化」不等于「任务自动恢复」：
>
> - 重启时正在进行的 SSE 响应会断开，前端需要重新拉历史或重发请求，不会自动接着原连接推送；
> - 如果进程在节点执行到一半时退出，未提交的事务会回滚，本次模型调用或工具调用需要用户重新触发；暂停在 `interrupt` 的任务虽然状态还在，但也需要用户再次操作（点确认或取消）才会继续；
> - 后台异步任务、定时任务、队列消息并没有持久化机制，不会因为状态表存在就自动执行；
> - 多实例场景还要保证同一线程不被并发处理（当前演示版无分布式锁）。
>
> 如果要做到任务级可靠恢复，需要引入任务队列/工作流引擎、幂等键、超时重试和断线重连机制；Checkpointer 只负责图状态的可恢复，不负责调度未完成的任务。

### 6.7 如何评价一次端到端对话是不是成功？

> ⚡ **回答参考：**
>
> 我会分结果、过程和安全三层看：
>
> - **结果层**：用户任务是否完成——选型是否给出符合条件的产品卡片并回答问题、找桩是否返回真实站点/电价/估算明细、报修是否在用户确认后生成工单号；用户是否有明确下一步或得到可执行信息。拒绝/取消、信息不足时合理追问也算成功。
> - **过程层**：意图是否路由正确、工具是否调对且参数合理、轮次与延迟是否可接受、是否出现异常降级过频繁；回答是否只使用工具事实、引用是否对应原文，不出现「答非所问」或「编造数据」。
> - **安全与体验层**：安全关键词是否零延迟给出正确处置；没有误把未确认的草稿说成已提交；前端是否清晰展示文本、卡片、引用和确认按钮，刷新后能否恢复。
>
> 评价数据来自评测集 + 线上日志/反馈：任务完成率、fallback 比例、工具异常率、平均轮次和耗时、用户满意度/转人工率等。

### 6.8 如果让你介绍最难的两个问题，你怎么回答？

> ⚡ **回答参考（示例，可按真实经历替换）：**
>
> **第一个是报修工单的中断确认闭环。** 难点在于既要让模型自动收集信息、生成草稿，又不能让模型直接写库，还要支持刷新恢复和不重复建单。我的做法是把写操作收敛到 `ticket_confirm` 节点：`prepare_fault_ticket` 只生成草稿，节点用 `interrupt` 暂停并把结构化确认信息推给前端；用户确认后前端再次请求并携带 `decision`，后端用 `Command(resume=...)` 恢复。这里踩到的关键点是：恢复不是从暂停行继续，而是重新进入节点从头执行，所以 `interrupt` 前不能有任何副作用，我把建单逻辑全部放在 `interrupt` 之后并加清晰分支。同时历史接口从 Checkpointer 快照恢复消息、卡片和中断，刷新不丢待确认。最终实现了可控写操作，模型无法绕过确认建单。
>
> **第二个是 RAG 父子分块与引用一致性。** 难点在于手册很长、表格多，单纯固定长度切分检索不准，返回太短又丢失上下文。我按 Markdown 标题切父块、递归切子块，子块拼接章节路径后入 Milvus，父块存 PostgreSQL；检索时先按型号过滤，失败回退全库，子块召回后用 `parent_id` 去重保序回表取父块，并生成 `source_id` 同时交给模型和前端卡片，保证正文引用与来源列表同源。之后又通过调整 `fetch_k/k`、支持可选 `gte-rerank` 重排优化召回精度。这个过程让我理解了「检索粒度、上下文完整性、引用可追溯」三者要一起设计。
>
> 另外，工程上还有一个真实的兼容性问题：在 Windows 下 Psycopg 异步连接与默认 Proactor 事件循环不兼容，启动会报错，最后在入口按平台设置 `SelectorEventLoopPolicy` 解决；这类问题也让我更关注异步组件的运行环境差异。

---

## 7. 面试练习与复习路径

### 7.1 准备一场十分钟项目演示

建议按「环境 → 首页 → 助手主链路 → 中断与恢复 → 收尾」的顺序，控制在 10 分钟内：

1. **1 分钟 · 开场与架构**：打开 [README.md](README.md) 的架构图，说明前后端分离、FastAPI + LangGraph、PostgreSQL + Milvus、Agent 主图六个工作流。
2. **1 分钟 · 官网首页**：演示国标/欧标/美标与分类筛选、产品详情弹窗；点开「容量测算」Tab，输入变压器容量与两档功率，展示多方案结果；「项目案例」Tab 展示分类卡片。
3. **2 分钟 · 产品选型 + RAG**：登录进入智能助手，问「我想给家用车位选一台 7kW 交流桩」，展示产品卡片；再追问「安装接线有什么安全要求」，展示带 `[Sxxxxxx]` 引用的回答，点击打开引用抽屉。
4. **2 分钟 · 找桩与计费**：问「杭州西湖附近有什么充电站，充 50 度电多少钱」，展示站点卡片与分时电价估算。
5. **2 分钟 · 故障报修 + 中断确认**：问「充电桩报 E02，充一会就跳枪」，展示故障排查建议；说「帮我报修，站点 XX，桩号 XX」，展示确认卡片；先刷新页面演示待确认卡片恢复，再点确认，展示工单号与工单卡片。
6. **1 分钟 · 安全与转人工**：输入「充电桩冒烟了」展示安全拦截；输入「转人工」展示公司联系方式。
7. **1 分钟 · 总结与反思**：强调「规则 + LLM + 降级」「写操作 interrupt 确认」「父子分块与引用」「SSE 事件与 Checkpointer 恢复」，最后主动说出当前演示态不足与生产化优化方向（JWT、限流、Token 级流式、同线程并发锁、混合检索与评测集）。

演示前确认：`deploy` 下容器已启动、数据库已初始化、`agent-service/.env` 中的 `DEEPSEEK_API_KEY` 为真实可用值、知识库已执行 `uv run python scripts/ingest_rag.py` 入库。

### 7.2 每一条简历职责准备四份证据

| 简历职责 | 四份证据准备方向 |
|---|---|
| LangGraph 意图路由 + 子工作流 | ① 代码位置：`agents/orchestrator.py`、`agents/intent_router.py`；② 运行证据：路由日志 `意图识别完成，intent:..., reason:...` 或对话截图；③ 设计证据：安全/寒暄/转人工规则 + 结构化输出 + fallback 降级；④ 边界认知：规则覆盖有限、路由只传上一轮上下文、多轮指代可增强 |
| 报修 `interrupt` 人机确认 | ① 代码位置：`agents/fault_repair.py`、`agents/tools.py` 的 `prepare_fault_ticket`；② 运行证据：确认卡片、刷新恢复、`报修工单已提交成功，工单号：FT...` 日志与工单卡片；③ 数据证据：`fault_tickets` 记录只在确认后产生；④ 边界认知：节点恢复会重跑前半段、写库必须放 interrupt 之后、生产需幂等键 |
| RAG 父子分块 + 引用溯源 | ① 代码位置：`rag/pipeline.py`、`rag/retriever.py`、`modules/chat_thread/service.py`；② 运行证据：回答中 `[Sxxxxxx]` 与引用抽屉原文；③ 数据证据：`parent_chunks` 与 Milvus 子块 metadata 的 `parent_id` 对应；④ 边界认知：当前无 BM25、`fetch_k/k` 与重排开关、引用依赖提示词可加程序校验 |
| POST SSE 多事件流 | ① 代码位置：`modules/chat/service.py`、`modules/chat/router.py`、前端 `api.ts`；② 运行证据：Network 中 `event: message / additional_info / interrupt / done`；③ 设计证据：`yielded_count` 与 `info_key` 去重、`Command(resume=...)` 恢复；④ 边界认知：当前是消息级而非 Token 级流式、无同线程并发锁 |
| 容量测算引擎 | ① 代码位置：`modules/capacity/engine.py`、`service.py`；② 运行证据：前端多方案结果与告警；③ 设计证据：`Decimal`、容量折算公式、多策略枚举与边界校验；④ 边界认知：场景参数可配置、未接入 Agent 工具、属于确定性计算而非模型能力 |

准备证据时尽量做到「能打开、能复现、能解释为什么这样做、能说清局限」。

### 7.3 自测：不看笔记能否回答这些问题

- [ ] 能用 1 分钟、3 分钟分别介绍项目，并说清业务定位与个人职责边界
- [ ] 能画出整体架构与主图分支，解释每个工作流用什么工具、输出什么卡片
- [ ] 能讲清路由的四层顺序：安全正则 → 寒暄正则 → 转人工正则 → LLM 结构化输出 → fallback
- [ ] 能讲清 `interrupt` 的触发、SSE 推送、`Command(resume=...)` 恢复、刷新恢复与写库位置
- [ ] 能解释 `active_workflow` / `previous_workflow`、`thread_id` / `user_id` 在 config 与状态中的作用
- [ ] 能完整描述 RAG 离线与在线链路，包括 MinerU、Markdown 规整、父子块字段、去重保序回表、引用 `source_id`
- [ ] 能解释 `fetch_k` 与 `k`、`charger_model_id` 先过滤后回退、Embedding 与 Rerank 区别、为何当前不是 BM25
- [ ] 能讲清 `yielded_count` 与 `info_key` 如何避免重复推送，为什么刷新后引用还能展示
- [ ] 能说明为什么模型不能直接写库、工单如何做到「确认后才创建」、如何防止模型伪造事实
- [ ] 能如实说出 3 个当前项目的不足与对应生产化方案

### 7.4 对应资料与源码索引

- **项目说明与架构图**：[README.md](README.md)
- **Agent 编排**：`agent-service/app/agents/orchestrator.py`、`intent_router.py`、`agent_runtime.py`、`tools.py`、`fault_repair.py`、`charger_advisor.py`、`station_service.py`、`schemas.py`
- **RAG**：`agent-service/app/rag/pipeline.py`、`retriever.py`、`repository.py`、`embeddings.py`；入库脚本 `agent-service/scripts/ingest_rag.py`；知识文档 `agent-service/data/raw/kb/`
- **业务模块**：`agent-service/app/modules/chat/`（SSE）、`chat_thread/`（会话与历史恢复）、`charger_model/`、`station/`、`fault_ticket/`、`capacity/`（`engine.py` 容量算法）
- **基础设施**：`agent-service/app/infra/database.py`、`checkpointer.py`；`app/main.py`（lifespan、路由注册）
- **数据库初始化**：`deploy/postgres/init/01-init-biz-schema.sql`、`02-init-agent-schema.sql`、`03-seed-charger-products.sql`、`04-capacity-scenarios.sql`
- **前端关键文件**：`frontend/src/App.vue`、`components/AdvisorPage.vue`、`api.ts`、`additionalInfo.ts`、`casesData.ts`
- **运行命令**：
  - 基础设施：`cd deploy && docker compose up -d`
  - 后端：`cd agent-service && uv sync && uv run python -m app.main`（建议先执行 `uv run python scripts/ingest_rag.py` 完成知识库入库）
  - 前端：`cd frontend && npm install && npm run dev`

---

*本文档仅作为面试准备参考，请结合个人真实参与内容与简历口径调整表述，确保对文中提到的每一处实现都能讲清「为什么这样做、还有什么不足」。*

