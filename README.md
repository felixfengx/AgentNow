# AgentNow

桌面 Agent 客户端的初始化脚手架。前后端放在同一个仓库：

- **前端**：Electron + electron-vite + React 19 + TypeScript（strict）+ Tailwind CSS 4 + shadcn/ui，用 pnpm 管理
- **后端**：Python + FastAPI + uvicorn + LangChain / LangGraph，用 uv 管理
- **模型**：Grok（通过 `langchain-xai` 接入，配置见 `backend/.env.example`）

当前已接入基于 assistant-ui 的流式聊天界面和后端聊天接口，业务工具和 Agent 工具还没有实现。

## 项目结构

```
AgentNow/
├─ package.json              # 前端依赖与脚本（packageManager: pnpm@10.14.0）
├─ pnpm-workspace.yaml       # pnpm 配置：放行 electron / esbuild 的安装脚本
├─ electron.vite.config.ts   # electron-vite 配置（React、Tailwind、@ 别名）
├─ tsconfig*.json            # tsconfig.node.json（主进程/preload）、tsconfig.web.json（渲染进程）
├─ components.json           # shadcn/ui 配置
├─ eslint.config.js  .prettierrc  .editorconfig  .gitignore
├─ src/
│  ├─ main/index.ts          # 主进程：启动/关闭 Python 后端、创建窗口
│  ├─ preload/index.ts       # 只通过 contextBridge 暴露 backendUrl
│  └─ renderer/
│     ├─ index.html
│     └─ src/
│        ├─ main.tsx  App.tsx  index.css
│        ├─ api/
│        │  ├─ http.ts       # axios 封装：普通接口
│        │  ├─ stream.ts     # fetch-event-source 封装：SSE POST，支持中途取消
│        │  ├─ chat.ts       # 聊天流式接口
│        │  └─ types.gen.ts  # 由 openapi-typescript 生成
│        ├─ hooks/useAgentStream.ts   # 数据层：assistant-ui 运行时与流式对话
│        ├─ stores/app.ts             # Zustand：后端连接状态、界面主题
│        ├─ components/
│        │  ├─ ui/           # shadcn/ui 组件
│        │  ├─ chat/         # 通用聊天 UI 层（assistant-ui 组件）
│        │  └─ tool-ui/      # 业务 tool-ui 层
│        ├─ pages/ChatPage.tsx
│        └─ lib/utils.ts     # shadcn 的 cn()
└─ backend/
   ├─ pyproject.toml  uv.lock  .env.example  README.md
   ├─ app/
   │  ├─ main.py             # FastAPI 入口、CORS、挂载路由
   │  ├─ config.py           # pydantic-settings 配置
   │  ├─ api/                # 接口层：health.py、chat.py、schemas.py
   │  ├─ agent/              # Agent 层：graph.py、state.py、context.py、prompts.py、mcp.py、tools/、middleware/
   │  ├─ services/           # 业务层
   │  ├─ clients/            # 外部层
   │  ├─ rag/                # 检索
   │  └─ memory/             # checkpointer、store
   ├─ tests/                 # pytest 单测
   └─ evals/
```

## 各层职责

### 后端

| 层          | 目录                                      | 职责                                                                        |
| ----------- | ----------------------------------------- | --------------------------------------------------------------------------- |
| 接口层      | `backend/app/api/`                        | 只管 HTTP：收请求、参数校验、鉴权、流式响应，然后调用 agent 或 services     |
| Agent 层    | `backend/app/agent/`                      | 只管模型、工具和中间件的组装。工具写得薄：描述 + 参数校验 + 调用 services   |
| 业务层      | `backend/app/services/`                   | 真正的业务逻辑（查运单、算报价、表单校验等），可被 Agent 工具和普通接口复用 |
| 外部层      | `backend/app/clients/`                    | 对接数据库、公司业务系统接口、第三方服务                                    |
| 检索 / 记忆 | `backend/app/rag/`、`backend/app/memory/` | 文档切分与检索；checkpointer、store 配置                                    |

权限这类安全逻辑要在工具或 service 内部再校验一次，不能只依赖中间件或提示词。

### 前端

渲染进程直接用 fetch / axios 请求 `http://127.0.0.1:8765` 上的后端，不经过主进程 IPC 转发。主进程只负责启动和关闭后端、管理窗口。

前端分三层，互相独立：

1. **数据层** `hooks/useAgentStream.ts` + `api/`：发请求、解析流式事件、维护消息状态
2. **通用聊天 UI** `components/chat/`：消息列表、输入框、Markdown 渲染，只消费数据层给出的数据
3. **业务 tool-ui** `components/tool-ui/`：按工具名渲染业务组件，例如运单卡片、审批弹窗、货源表单

请求封装：

- 普通接口用 `api/http.ts`（axios 实例，统一 baseURL 和拦截器）
- 流式接口用 `api/stream.ts`（`@microsoft/fetch-event-source`，SSE POST；原生 EventSource 只支持 GET）。传入 `AbortSignal` 可以中途取消，并且已关闭自动重连

## 环境要求

- Node.js 22 或更高（开发机为 Node 24）
- pnpm 10（`package.json` 里写的是 `pnpm@10.14.0`；启用了 corepack 的话会自动使用这个版本）
- npm 源：项目根目录的 `.npmrc` 固定使用官方源 `https://registry.npmjs.org/`
- Python 3.12 或更高（开发机为 Python 3.13）
- uv（后端依赖管理）

## 首次安装（Windows PowerShell）

```powershell
cd D:\personCode\AgentNow
pnpm install

cd backend
uv sync
cd ..
```

`XAI_API_KEY` 如果已经设置在用户级环境变量里，后端会直接读到，不需要再写进文件。需要覆盖其他配置时，把 `backend/.env.example` 复制成 `backend/.env` 再修改。系统环境变量的优先级高于 `.env`。

LangSmith 追踪同样只从环境变量读取。在 `backend/.env` 设置 `LANGSMITH_TRACING=true`、`LANGSMITH_API_KEY`、`LANGSMITH_AGENT_ID` 和 `LANGSMITH_AGENT_ENVIRONMENT` 后，LangChain 调用会自动上报到对应 Agent 的环境。账号不在默认 GCP US 时还要设置 `LANGSMITH_ENDPOINT`。追踪密钥不能注册 Agent，需要先在 LangSmith 里用相同 identifier 连接外部 Agent。

## 开发启动

```powershell
pnpm dev
```

`pnpm dev` 会启动 electron-vite 和 Electron 窗口，主进程同时在 `backend` 目录下执行 `uv run uvicorn app.main:app --port 8765` 拉起后端。关闭应用时主进程会结束后端；Windows 下用 `taskkill /T /F` 结束整棵子进程树。

只想单独调试后端时：

```powershell
pnpm backend:dev
```

接口文档：http://127.0.0.1:8765/docs

## 常用脚本

| 命令                              | 说明                                                                    |
| --------------------------------- | ----------------------------------------------------------------------- |
| `pnpm dev`                        | 启动桌面应用（同时启动后端）                                            |
| `pnpm build`                      | 类型检查并构建到 `out/`                                                 |
| `pnpm typecheck`                  | TypeScript 类型检查（主进程 + 渲染进程）                                |
| `pnpm lint`                       | ESLint                                                                  |
| `pnpm format`                     | Prettier 格式化                                                         |
| `pnpm gen:api`                    | 后端启动后，从 `/openapi.json` 生成 `src/renderer/src/api/types.gen.ts` |
| `pnpm backend:dev`                | 单独启动后端（带热重载）                                                |
| `pnpm backend:test`               | 运行后端 pytest                                                         |
| `cd backend; uv run ruff check .` | 后端代码检查                                                            |

## 聊天功能

- 界面使用 assistant-ui 的 `Thread` 和 `ThreadList`，外层布局使用 shadcn/ui 的 `Sidebar`。
- 主题色为 `#1E76D6`，辅助色为青绿 `#0E7C7E` 和琥珀 `#E8A33D`，定义在 `src/renderer/src/index.css`。
- 前端通过 `POST /api/chat/stream` 发送当前会话的历史消息，后端用 SSE 返回 `token`、`reasoning`、`tool`、`error`、`done` 事件。
- 查询运单走 LangChain 工具调用：模型绑定 `query_waybills` 后自行发起工具调用，后端执行工具并把结果交回模型分析。运单相关说明不写进固定系统提示词，只在本轮需要时作为动态提示词注入。模型分析完成后，前端再弹出登录框或运单卡片。未登录时弹出手机号和验证码登录框。提问里的运输状态、单号、发货地、收货地、联系人、日期等会映射到查询参数。登录成功后，用户元信息会持久化到本机，重启后端后仍可恢复会话。
- 会话列表和历史消息保存在本机 `localStorage`。
- 新增组件：`pnpm dlx shadcn@latest add <组件名>`。assistant-ui 组件默认会装到 `components/assistant-ui/`，需要移到 `components/chat/assistant-ui/`。

## 下一步计划

1. 接入 checkpointer，让会话在后端持久化
2. 第一个业务：一段话预填货源表单（结构化输出 + 表单草稿 + 提交前人工确认）
