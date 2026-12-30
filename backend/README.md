# backend

AgentNow 的 Python 后端（FastAPI + LangChain，uv 管理）。

## 分层职责

| 目录            | 职责                                                                        |
| --------------- | --------------------------------------------------------------------------- |
| `app/main.py`   | FastAPI 入口、CORS（只放行本机来源）、挂载路由                              |
| `app/config.py` | pydantic-settings 读取配置（XAI_API_KEY、XAI_BASE_URL、MODEL_NAME、PORT）   |
| `app/api/`      | 接口层：只管 HTTP（收请求、校验、流式响应）                                 |
| `app/agent/`    | Agent 层：只管模型、工具和中间件的组装（`tools/`、`middleware/`、`mcp.py`） |
| `app/services/` | 业务层：真正的业务逻辑，可被 Agent 工具和普通接口复用                       |
| `app/clients/`  | 外部层：对接数据库、公司系统接口                                            |
| `app/rag/`      | 文档切分、向量化、检索                                                      |
| `app/memory/`   | checkpointer、store 配置                                                    |
| `tests/`        | pytest 单测                                                                 |
| `evals/`        | 评测数据集与脚本                                                            |

## 常用命令（在 backend 目录下）

```powershell
uv sync
uv run uvicorn app.main:app --reload --port 8765
uv run pytest
uv run ruff check .
```

聊天接口：`POST /api/chat/stream`，请求体为 `{"thread_id": "...", "messages": [{"role": "user", "content": "..."}]}`，以 SSE 返回 `token`、`reasoning`、`error`、`done` 事件。

接口文档：启动后打开 http://127.0.0.1:8765/docs
