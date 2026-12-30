"""运行时上下文：一次运行中固定不变的只读配置，例如当前用户。"""

from dataclasses import dataclass

from app.services.session_store import get_session, mask_phone


@dataclass
class AgentContext:
    user_id: str = ""
    phone_masked: str = ""
    logged_in: bool = False
    driver_status: str = ""
    password_modify_num: int | None = None


def build_agent_context() -> AgentContext:
    session = get_session()
    if session is None:
        return AgentContext()
    return AgentContext(
        user_id=session.user_id,
        phone_masked=mask_phone(session.phone),
        logged_in=True,
        driver_status=session.driver_status,
        password_modify_num=session.password_modify_num,
    )
