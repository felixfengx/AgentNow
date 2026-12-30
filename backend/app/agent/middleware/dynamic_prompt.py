"""按运行时上下文和当前提问生成临时系统提示词。"""

from langchain.agents.middleware import ModelRequest, dynamic_prompt

from app.agent.context import AgentContext
from app.agent.prompts import build_system_prompt


def _context_fields(request: ModelRequest) -> dict[str, str | bool]:
    context = request.runtime.context
    if isinstance(context, AgentContext):
        return {
            "logged_in": context.logged_in,
            "user_id": context.user_id,
            "phone_masked": context.phone_masked,
            "driver_status": context.driver_status,
        }
    return {
        "logged_in": False,
        "user_id": "",
        "phone_masked": "",
        "driver_status": "",
    }


@dynamic_prompt
def runtime_system_prompt(request: ModelRequest) -> str:
    fields = _context_fields(request)
    return build_system_prompt(
        list(request.messages),
        logged_in=bool(fields["logged_in"]),
        user_id=str(fields["user_id"]),
        phone_masked=str(fields["phone_masked"]),
        driver_status=str(fields["driver_status"]),
    )
