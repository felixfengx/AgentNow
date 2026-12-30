# AgentNow — 给后续 Agent 的说明

这是桌面 Agent 客户端脚手架。后续开发以本文件为准；产品说明见 `README.md`。负责人在 Windows 上开发，所有改动必须同时兼容 Windows 和 Linux。

当前仓库已有基础聊天功能。不要擅自加业务功能，除非任务明确要求。

## 安装

前端（仓库根目录，pnpm，版本以 `package.json` 的 `packageManager` 为准：`pnpm@10.14.0`）：

```bash
pnpm install
```

后端（`backend/`，uv，Python >= 3.12）：

```bash
cd backend
uv sync
```

如果当前环境没有 `uv`，先安装再执行 `uv sync`。Cloud Agent 的 Linux 环境默认可能没有 uv。

Electron 42 起不再通过 `postinstall` 下载二进制。`pnpm install` 成功后如果要启动桌面端，先执行：

```bash
node node_modules/electron/install.js
```

需要覆盖默认配置时，把 `backend/.env.example` 复制为 `backend/.env`。`backend/.env` 已被 git 忽略，禁止提交。

## 完成前必须通过的检查

在仓库根目录执行前端检查：

```bash
pnpm install
pnpm typecheck
pnpm lint
pnpm build
```

在 `backend/` 执行后端检查：

```bash
cd backend
uv sync
uv run pytest
uv run ruff check .
uv run ruff format --check .
```

启动后端并确认健康检查：

```bash
cd backend
uv run uvicorn app.main:app --host 127.0.0.1 --port 8765
```

另开终端：

```bash
curl http://127.0.0.1:8765/api/health
```

响应必须是 JSON，且 `status` 为 `ok`。Electron 窗口启动是可选的；无头环境只跑上述命令即可。

## 分层

后端：

| 层          | 目录                                      | 职责                                                                      |
| ----------- | ----------------------------------------- | ------------------------------------------------------------------------- |
| 接口层      | `backend/app/api/`                        | 只处理 HTTP：收请求、参数校验、鉴权、流式响应，然后调用 agent 或 services |
| Agent 层    | `backend/app/agent/`                      | 只组装模型、工具和中间件                                                  |
| 业务层      | `backend/app/services/`                   | 真正的业务逻辑，可被 Agent 工具和普通接口复用                             |
| 外部层      | `backend/app/clients/`                    | 数据库、公司业务系统、第三方服务                                          |
| 检索 / 记忆 | `backend/app/rag/`、`backend/app/memory/` | 文档切分与检索；checkpointer、store                                       |

前端渲染进程直接请求 `http://127.0.0.1:8765`，不经过主进程 IPC。主进程只负责启动/关闭后端和管理窗口。

1. 数据层：`src/renderer/src/hooks/useAgentStream.ts` + `src/renderer/src/api/`
2. 通用聊天 UI：`src/renderer/src/components/chat/`
3. 业务 tool-ui：`src/renderer/src/components/tool-ui/`

普通接口走 `api/http.ts`（axios），流式接口走 `api/stream.ts`（`@microsoft/fetch-event-source`）。

## 编码约定

- TypeScript 使用 strict；不要为了过检查而关掉严格选项。
- 一个工具一个文件，放在 `backend/app/agent/tools/`。
- 一个中间件一个文件，放在 `backend/app/agent/middleware/`。
- 工具保持薄：描述、参数校验，然后调用 `services`。业务逻辑不要写进工具或 API 路由。
- 权限等安全校验必须写在 services 或 tools 内部，不能只靠中间件或提示词。
- 前端组件按现有目录分层，不要把请求逻辑写进纯 UI 组件。
- 前端组件库使用 shadcn/ui（`components/ui/`），聊天组件使用 assistant-ui（`components/chat/assistant-ui/`）。
- 主题色是 `#1E76D6`，颜色统一使用 `src/renderer/src/index.css` 里的主题变量。
- 后端接口有变化时，启动后端后执行 `pnpm gen:api` 更新 `src/renderer/src/api/types.gen.ts`。

## 模型与密钥

- 模型是 Grok，通过 `langchain-xai` 接入。
- 默认配置见 `backend/.env.example`：`XAI_BASE_URL=https://api.grok.com/v1`，`MODEL_NAME=grok-4.7`。
- `XAI_API_KEY` 只从环境变量读取。系统环境变量优先于 `.env`。
- 禁止把密钥、token、`.env` 写进代码、日志、提交或文档示例的真实值。

## Cloud Agent

仓库级环境配置在 `.cursor/environment.json`：`baseInstall` 安装固定版本的 uv，`install` 执行 `pnpm install`、下载 Electron 二进制、`uv sync`。

Cloud Agent 跑在 Linux 上。改依赖或脚本时保持 Windows 可用：路径用跨平台写法，不要引入只能在 bash 里跑的 `package.json` 脚本，也不要删掉 lockfile 里的 Windows / Linux 可选原生包。
