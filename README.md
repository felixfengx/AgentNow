# AgentNow

桌面 Agent 客户端的初始化脚手架。前后端放在同一个仓库：

- **前端**：Electron + electron-vite + React 19 + TypeScript（strict）+ Tailwind CSS 4 + shadcn/ui，用 pnpm 管理
- **后端**：Python + FastAPI + uvicorn + LangChain / LangGraph，用 uv 管理
- **模型**：Grok（通过 `langchain-xai` 接入，配置见 `backend/.env.example`）

当前只完成了工程初始化，没有写任何业务逻辑、工具或 Agent 代码。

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
│        │  └─ types.gen.ts  # 占位：由 openapi-typescript 生成
│        ├─ hooks/useAgentStream.ts   # 数据层骨架
│        ├─ stores/app.ts             # Zustand：后端连接状态
│        ├─ components/
│        │  ├─ ui/           # shadcn 组件（button、card、badge）
│        │  ├─ chat/         # 通用聊天 UI 层
│        │  └─ tool-ui/      # 业务 tool-ui 层
│        ├─ pages/
│        └─ lib/utils.ts     # shadcn 的 cn()
└─ backend/
   ├─ pyproject.toml  uv.lock  .env.example  README.md
   ├─ app/
   │  ├─ main.py             # FastAPI 入口、CORS、挂载路由
   │  ├─ config.py           # pydantic-settings 配置
   │  ├─ api/                # 接口层：health.py、schemas.py
   │  ├─ agent/              # Agent 层：graph.py、state.py、context.py、prompts.py、mcp.py、tools/、middleware/
   │  ├─ services/           # 业务层
   │  ├─ clients/            # 外部层
   │  ├─ rag/                # 检索
   │  └─ memory/             # checkpointer、store
   ├─ tests/test_health.py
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

## 下一步计划

1. 后端：用 FastAPI + `sse-starlette` 实现 `/api/chat/stream` 流式接口，接入 LangChain `create_agent` 和 Grok
2. 前端：实现 `useAgentStream`，解析流式事件并维护消息状态
3. 聊天界面接入 assistant-ui（目前未安装），通用聊天 UI 放在 `components/chat/`
4. 接入 checkpointer，让会话可以持久化
5. 第一个业务：一段话预填货源表单（结构化输出 + 表单草稿 + 提交前人工确认）
