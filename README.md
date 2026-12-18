# 奥能电源智能充电桩 Agent 平台

面向 C 端车主的充电桩产品与智能充电服务平台，提供充电桩产品选型、充电站与电价查询、故障自检与报修工单、会话管理等能力。一期聚焦“C 端车主服务 + 产品选型”，设备远程启停、重启等控制能力规划在二期。

## 技术栈

| 层次 | 技术选型 |
|---|---|
| 前端 | Vue 3、TypeScript、Ant Design Vue 4、Vite 6、pnpm |
| 后端 | Python 3.14、FastAPI、Uvicorn、Pydantic v2 |
| Agent 编排 | LangGraph、LangChain、PostgreSQL Checkpointer |
| 大模型 | DeepSeek（`CHAT_MODEL`）、DashScope（重排等能力） |
| 关系数据库 | PostgreSQL 16、SQLAlchemy 2（asyncpg）、psycopg |
| 向量数据库 | Milvus 3 + etcd + MinIO + Attu |
| RAG 管线 | MinerU（PDF 解析）、Markdown 结构化、父子分块、Milvus 混合检索、可选重排 |
| 向量化 | 可配置 Ollama（默认 `qwen3-embedding:0.6b`）或 fastembed（本地兜底 `BAAI/bge-small-zh-v1.5`） |
| 部署 | Docker Compose、Nginx 前端容器、uv 管理 Python 依赖 |

## 总体架构

```mermaid
flowchart LR
    U[用户浏览器] --> FE[Vue 3 前端<br/>首页 / 智能助手]
    FE -->|REST / SSE| BE[FastAPI agent-service]
    BE --> AG[LangGraph Agent<br/>意图路由 + 子工作流]
    BE --> PG[(PostgreSQL 16<br/>业务表 + 会话 + Checkpointer)]
    BE --> ML[(Milvus<br/>charger_kb_collection)]
    AG --> LLM[DeepSeek / DashScope]
    AG --> TOOLS[业务工具集]
    TOOLS --> PG
    TOOLS --> RAG[RAG 检索管线]
    RAG --> ML
    RAG --> PG
    RAG --> EMB[Embedding / Rerank]
    DOC[充电桩知识文档<br/>data/raw/kb] --> ING[ingest_rag.py] --> ML
    ING --> PG
```

## 目录结构

```text
aoneng-charging/
├── agent-service/                 # FastAPI + LangGraph 后端
│   ├── app/
│   │   ├── main.py                # 应用入口、生命周期、路由注册
│   │   ├── core/                  # 配置、日志、异常
│   │   ├── infra/                 # 数据库连接池、Checkpointer
│   │   ├── agents/                # 意图路由、子工作流、工具
│   │   ├── rag/                   # 文档解析、切分、向量化、检索
│   │   ├── modules/               # 业务模块（型号、站点、工单、会话）
│   │   └── common/                # 公共模型与 Schema
│   ├── scripts/ingest_rag.py      # 知识文档入库脚本
│   ├── data/raw/kb/               # 充电桩知识文档
│   └── pyproject.toml / uv.lock   # Python 依赖锁文件
├── frontend/                      # Vue 3 前端
│   ├── src/
│   │   ├── App.vue                # 页面路由与会话状态
│   │   ├── components/            # 首页、产品卡片、助手页等
│   │   ├── api.ts / auth.ts       # 接口与登录态
│   │   ├── additionalInfo.ts      # 对话扩展卡片归一化
│   │   └── styles.css             # 暗色科技风样式
│   ├── public/products/           # 产品图片资源
│   └── package.json / pnpm-lock.yaml
└── deploy/
    ├── docker-compose.yml         # PostgreSQL、Milvus、etcd、MinIO、Attu
    └── postgres/init/             # 数据库初始化脚本与产品种子数据
```

## 后端架构

### 1. 应用启动链路

`app/main.py` 通过 FastAPI `lifespan` 完成初始化：

1. 检查 PostgreSQL 连接
2. 初始化 LangGraph PostgreSQL Checkpointer
3. 编译并加载充电桩 Agent 状态图
4. 应用关闭时释放 RAG、数据库与 Checkpointer 资源

注册接口模块：

- `/api/v1/chat`：对话接口，SSE 流式输出
- `/api/v1/chat-threads`：会话列表、创建、重命名、删除、历史消息
- `/api/v1/charger-models`：充电桩型号查询（支持标准、分类、功率等筛选）
- `/api/v1/stations`：充电站、桩状态与电价的种子数据查询
- `/api/v1/fault-tickets`：故障报修工单查询与创建
- `/health`：健康检查

### 2. Agent 编排

Agent 基于 LangGraph `StateGraph` 构建，状态中保存多轮会话、当前工作流、槽位与报修草稿。

```text
START -> route（意图路由）
          ├── product_select   充电桩选型顾问
          ├── station_service  找桩与电价助手
          ├── fault_repair     故障排查 -> ticket_confirm（interrupt 确认节点）
          ├── chitchat         闲聊
          ├── human_handoff    人工客服
          └── fallback         兜底
```

核心机制：

- **意图识别**：由 `intent_router.py` 识别 `product_select / station_service / fault_repair / human_handoff / chitchat / fallback`
- **安全拦截**：识别“起火、冒烟、漏电、触电”等安全关键词，直接返回安全提示并转人工
- **报修确认**：故障诊断后生成报修草稿，通过 LangGraph `interrupt` 暂停，用户确认或拒绝后恢复执行；确认后才写入 `fault_tickets`
- **会话持久化**：基于 PostgreSQL Checkpointer 保存图状态，支持刷新后恢复历史消息、扩展卡片与待确认操作
- **工具调用**：型号查询、文档检索、站点查询、电价查询、费用估算、故障码查询、报修建单、工单进度查询

### 3. RAG 知识库

- 知识文档位于 `agent-service/data/raw/kb/`，支持 Markdown 与 PDF
- PDF 通过 MinerU 解析，统一转换为 Markdown 结构化内容
- 采用父子分块：父块存入 PostgreSQL `parent_chunks`，子块写入 Milvus `charger_kb_collection`
- 检索支持向量/混合检索与可选重排，回答中附带来源章节引用，前端可打开引用详情抽屉
- 入库脚本：`uv run python scripts/ingest_rag.py`

### 4. 业务模块

| 模块 | 职责 |
|---|---|
| `charger_model` | 产品目录查询；支持国标/欧标/美标标准筛选、分类筛选及条件检索 |
| `station` | 充电站、充电桩状态、分时电价与费用估算 |
| `fault_ticket` | 故障码、报修工单创建与进度查询 |
| `chat` | 对话请求处理、LangGraph 流式输出、SSE 事件转换 |
| `chat_thread` | 会话线程管理与历史消息读取 |

## 前端架构

- **框架**：Vue 3 `<script setup>` + TypeScript + Vite
- **组件库**：Ant Design Vue 4，暗色主题与自定义霓虹科技风样式
- **路由**：轻量路径切换
  - `/`：充电桩产品首页
  - `/advisor`：智能充电助手（需登录）
- **核心组件**：
  - `HomePage.vue`：Hero 展示、标准筛选（默认国标）、分类筛选、产品网格、产品详情弹窗
  - `ProductCard.vue`：产品图片、功率、接口、亮点与价格卡片
  - `AuthModal.vue`：登录弹窗与表单校验
  - `AdvisorPage.vue`：会话列表、流式对话、快捷提问、报修确认、引用抽屉
  - `MessageContent.vue`：产品/站点/工单卡片与引用列表
  - `MarkdownMessage.vue`：Markdown 渲染、表格与来源引用
- **实时协议**：通过 POST SSE 接收 `message`、`additional_info`、`interrupt`、`done` 事件
- **会话状态**：登录态保存在 `localStorage`，请求通过 `x-user-id` 访问会话与工具接口

## 数据架构

### PostgreSQL（`charging` 数据库）

- **业务数据**：`charger_models`、`stations`、`chargers`、`tariffs`、`fault_codes`、`fault_tickets`
- **会话与知识数据**：`chat_threads`、`parent_chunks`
- **Agent 状态**：LangGraph Checkpointer 自动创建 `checkpoints`、`checkpoint_blobs`、`checkpoint_writes` 等表
- **初始化脚本**：
  - `deploy/postgres/init/01-init-biz-schema.sql`：业务表与演示站点/故障码数据
  - `deploy/postgres/init/02-init-agent-schema.sql`：父块与会话表结构
  - `deploy/postgres/init/03-seed-charger-products.sql`：全量充电桩产品种子数据
- 产品目录运行时只依赖 PostgreSQL，不连接 MySQL；产品数据按 4 个系列维护：交流桩、直流桩、大功率柔性群充、智慧储充系统

### Milvus

- 独立向量集合：`charger_kb_collection`
- 存储知识文档子块向量与检索元数据，配合 PostgreSQL 父块实现上下文扩展
- 开发环境需先启动 Milvus（或使用已有 Milvus 实例）并执行一次知识库入库

## 本地运行

### 后端

```powershell
cd agent-service
uv sync
uv run python -m app.main
```

默认监听 `http://127.0.0.1:8001`。

知识库初始化：

```powershell
cd agent-service
uv run python scripts/ingest_rag.py
```

### 前端

```powershell
cd frontend
pnpm install
pnpm dev
```

默认访问 `http://127.0.0.1:5173`，开发代理转发 `/api` 到 `http://127.0.0.1:8001`。

生产构建：

```powershell
cd frontend
pnpm run build
```

### 基础设施

```powershell
cd deploy
docker compose up -d
```

包含 PostgreSQL、etcd、MinIO、Milvus、Attu 等服务；首次启动会自动执行 `deploy/postgres/init` 下的初始化脚本。

## 配置说明

- 后端配置：`agent-service/.env`
  - 应用：`APP_NAME`、`APP_HOST`、`APP_PORT`、`APP_DEBUG`
  - PostgreSQL：`DB_HOST`、`DB_PORT`、`DB_NAME`、`DB_USER`、`DB_PASSWORD`
  - 模型：`DEEPSEEK_API_KEY`、`CHAT_MODEL`、`DASHSCOPE_API_KEY`、`DASHSCOPE_BASE_URL`
  - RAG：`MINERU_TOKEN`、`MILVUS_HOST`、`MILVUS_PORT`、`MILVUS_COLLECTION_NAME`、`EMBEDDING_PROVIDER`、`EMBEDDING_MODEL`、`EMBEDDING_DIMENSIONS`、`RERANK_ENABLED`
- 前端配置：`frontend/.env.local`
  - `VITE_BACKEND_HOST`、`VITE_BACKEND_PORT`
- `.env` 已加入 `.gitignore`，请勿提交真实密钥

## 一期能力边界

已实现：

- 国标/欧标/美标产品筛选（默认国标）与产品分类筛选
- 产品咨询、多轮选型推荐、产品图片与参数卡片
- 充电站查询、分时电价与充电费用估算
- 故障码查询、故障自检、报修草稿确认与工单进度查询
- 安全关键词拦截、转人工、会话历史与引用来源展示

暂未实现（规划二期）：

- 充电桩远程启停、重启、远程诊断等设备控制
- 真实站点实时桩状态平台接口、支付与订单闭环
- 生产级 JWT 鉴权与细粒度权限审计
