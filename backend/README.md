# backend

AgentNow 的 Python 后端（FastAPI + LangChain，uv 管理）。

## 分层职责

| 目录            | 职责                                                                        |
| --------------- | --------------------------------------------------------------------------- |
| `app/main.py`   | FastAPI 入口、CORS（只放行本机来源）、挂载路由                              |
| `app/config.py` | pydantic-settings 读取配置（XAI_API_KEY、XAI_BASE_URL、MODEL_NAME、PORT、TAVILY_*、LANGSMITH_*） |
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

聊天接口：`POST /api/chat/stream`，请求体为 `{"thread_id": "...", "messages": [{"role": "user", "content": "..."}]}`，以 SSE 返回 `token`、`reasoning`、`tool`、`error`、`done` 事件。查询运单时由模型按工具调用流程发起 `query_waybills`，工具结果会再交给模型分析。登录成功后的用户元信息保存在 `backend/.data/user_session.json`，该文件已被 git 忽略。

搜索：当前模型名以 `grok` 开头时，绑定 Grok Responses API 的内置 `web_search`，由模型服务端执行。其他模型改为调用 `web_search` 工具，后端通过 Tavily 检索。`TAVILY_API_KEY` 只从环境变量或 `backend/.env` 读取。

运单查询：`POST /api/waybills/query`。业务网关接口是 `POST /app/api/deliveryNote/listByPage`，请求字段如下。用户提问中的对应信息会映射到这些参数；发货地、收货地会转成 6 位行政区划代码后再传给业务接口。

| 字段 | 说明 |
| --- | --- |
| `transportStatus` | 运输状态：1 待提货/待装运，2 待签收/已装运，3 已到达，4 已签收；空表示不限 |
| `selectCode` | 装车单号或运单号 |
| `payStatus` | 结算状态：1 未结款，2 部分结款，3 已结款，4 物流商结算 |
| `sendAddress` / `receiveAddress` | 发货地、收货地，传 6 位行政区划代码 |
| `relationPerson` | 关联联系人 |
| `vehicleId` | 车辆 ID |
| `loadTime` / `unloadTime` | 装货、卸货日期 |
| `loadTimePlan` / `unloadTimePlan` | 计划装货、计划卸货日期 |
| `busiAuditStatus` | 业务审核状态：0 待审核，1 审核通过，2 审核不通过 |
| `pageIndex` / `pageSize` | 分页，页码从 1 开始 |

接口文档：启动后打开 http://127.0.0.1:8765/docs
