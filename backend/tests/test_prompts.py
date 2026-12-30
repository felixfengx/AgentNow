from langchain_core.messages import AIMessage, HumanMessage, ToolMessage

from app.agent.prompts import (
    SYSTEM_PROMPT,
    WAYBILL_LOGIN_PROMPT,
    WAYBILL_TOOL_PROMPT,
    build_system_prompt,
)


def test_system_prompt_does_not_hardcode_tool_instructions() -> None:
    assert "query_waybills" not in SYSTEM_PROMPT
    assert "查询运单" not in SYSTEM_PROMPT


def test_dynamic_prompt_injects_waybill_instructions_only_when_needed() -> None:
    casual = build_system_prompt([HumanMessage(content="今天天气怎么样")])
    assert WAYBILL_TOOL_PROMPT not in casual
    assert WAYBILL_LOGIN_PROMPT not in casual
    assert "当前用户尚未登录" in casual

    logged_out_waybill = build_system_prompt([HumanMessage(content="查询已签收运单")])
    assert WAYBILL_LOGIN_PROMPT in logged_out_waybill
    assert WAYBILL_TOOL_PROMPT not in logged_out_waybill

    waybill = build_system_prompt(
        [HumanMessage(content="查询已签收运单")],
        logged_in=True,
        user_id="user-1",
        phone_masked="155****7531",
        driver_status="Y",
    )
    assert WAYBILL_TOOL_PROMPT in waybill
    assert "用户 ID：user-1" in waybill
    assert "155****7531" in waybill
    assert "司机状态：Y" in waybill


def test_dynamic_prompt_keeps_tool_instructions_during_analysis() -> None:
    prompt = build_system_prompt(
        [
            HumanMessage(content="查询运单"),
            AIMessage(
                content="",
                tool_calls=[
                    {
                        "name": "query_waybills",
                        "args": {"user_question": "查询运单"},
                        "id": "call_1",
                        "type": "tool_call",
                    }
                ],
            ),
            ToolMessage(content="{}", name="query_waybills", tool_call_id="call_1"),
        ],
        logged_in=True,
    )
    assert WAYBILL_TOOL_PROMPT in prompt
