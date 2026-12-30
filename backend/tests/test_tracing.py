import os

from app.config import Settings, apply_langsmith_env


def test_apply_langsmith_env_exports_tracing_settings(monkeypatch) -> None:
    for name in (
        "LANGSMITH_TRACING",
        "LANGSMITH_API_KEY",
        "LANGSMITH_AGENT_ID",
        "LANGSMITH_AGENT_ENVIRONMENT",
        "LANGSMITH_ENDPOINT",
        "LANGSMITH_WORKSPACE_ID",
    ):
        monkeypatch.delenv(name, raising=False)

    apply_langsmith_env(
        Settings(
            langsmith_tracing=True,
            langsmith_api_key="lsv2_tr_test",
            langsmith_agent_id="agent-now",
            langsmith_agent_environment="local",
            langsmith_endpoint="https://api.smith.langchain.com",
        )
    )

    assert os.environ["LANGSMITH_TRACING"] == "true"
    assert os.environ["LANGSMITH_API_KEY"] == "lsv2_tr_test"
    assert os.environ["LANGSMITH_AGENT_ID"] == "agent-now"
    assert os.environ["LANGSMITH_AGENT_ENVIRONMENT"] == "local"
    assert os.environ["LANGSMITH_ENDPOINT"] == "https://api.smith.langchain.com"
    assert "LANGSMITH_WORKSPACE_ID" not in os.environ


def test_apply_langsmith_env_keeps_existing_process_env(monkeypatch) -> None:
    monkeypatch.setenv("LANGSMITH_API_KEY", "already-set")
    monkeypatch.delenv("LANGSMITH_TRACING", raising=False)

    apply_langsmith_env(
        Settings(
            langsmith_tracing=True,
            langsmith_api_key="from-file",
            langsmith_agent_id="agent-now",
            langsmith_agent_environment="local",
        )
    )

    assert os.environ["LANGSMITH_API_KEY"] == "already-set"


def test_apply_langsmith_env_skips_when_tracing_disabled() -> None:
    before = os.environ.get("LANGSMITH_API_KEY")
    apply_langsmith_env(Settings(langsmith_tracing=False, langsmith_api_key="unused"))
    assert os.environ.get("LANGSMITH_API_KEY") == before
