"""Agent 提示词。系统提示词保持通用，工具说明由动态中间件按需注入。"""

from langchain_core.messages import BaseMessage, HumanMessage, ToolMessage

from app.services.waybill import contains_waybill_keyword

SYSTEM_PROMPT = (
    "你是 AgentNow 的智能助手。默认使用用户提问的语言回答，回答准确、简洁、有条理。"
    "需要分点、表格或代码时使用 Markdown 排版。不确定的信息请如实说明，不要编造。"
    "需要实时信息、新闻或公开网页资料时，使用当前可用的搜索能力，并根据检索结果回答，同时给出信息来源。"
)

WAYBILL_TOOL_PROMPT = (
    "当前对话需要查询运单。请调用 query_waybills 工具，把用户原话放入 user_question，"
    "并把提问中的运输状态、结算状态、审核状态、装车单号或运单号、发货地、收货地、"
    "联系人、车辆 ID、装货/卸货日期和分页映射到对应参数。"
    "工具返回后，必须根据真实结果分析再回答：先给结论，再补充数量、状态、路线等关键信息。"
    "详细运单会在分析完成后展示，不要编造数据，也不要重复调用已经返回结果的 query_waybills。"
    "若工具返回 need_login，明确告诉用户需要先输入手机号和验证码登录。"
)

WAYBILL_LOGIN_PROMPT = (
    "当前用户尚未登录，不能查询运单。请明确告诉用户需要先输入手机号和验证码登录，"
    "不要编造运单数据，也不要尝试调用查询工具。"
)


def message_text(message: BaseMessage) -> str:
    content = message.content
    return content if isinstance(content, str) else str(content)


def last_user_text(messages: list[BaseMessage]) -> str:
    for message in reversed(messages):
        if isinstance(message, HumanMessage):
            return message_text(message)
    return ""


def has_waybill_tool_result(messages: list[BaseMessage]) -> bool:
    last_human = -1
    for index, message in enumerate(messages):
        if isinstance(message, HumanMessage):
            last_human = index
    if last_human < 0:
        return False
    return any(
        isinstance(message, ToolMessage) and message.name == "query_waybills"
        for message in messages[last_human + 1 :]
    )


def user_memory_prompt(
    *,
    logged_in: bool,
    user_id: str = "",
    phone_masked: str = "",
    driver_status: str = "",
) -> str:
    if not logged_in:
        return "当前用户尚未登录。"
    parts = ["当前用户已登录。"]
    if user_id:
        parts.append(f"用户 ID：{user_id}。")
    if phone_masked:
        parts.append(f"手机号：{phone_masked}。")
    if driver_status:
        parts.append(f"司机状态：{driver_status}。")
    return "".join(parts)


def build_system_prompt(
    messages: list[BaseMessage],
    *,
    logged_in: bool = False,
    user_id: str = "",
    phone_masked: str = "",
    driver_status: str = "",
) -> str:
    """按当前对话和登录状态组装本轮系统提示词。"""
    parts = [
        SYSTEM_PROMPT,
        user_memory_prompt(
            logged_in=logged_in,
            user_id=user_id,
            phone_masked=phone_masked,
            driver_status=driver_status,
        ),
    ]
    user_text = last_user_text(messages)
    if contains_waybill_keyword(user_text) or has_waybill_tool_result(messages):
        parts.append(WAYBILL_TOOL_PROMPT if logged_in else WAYBILL_LOGIN_PROMPT)
    return "\n\n".join(parts)
