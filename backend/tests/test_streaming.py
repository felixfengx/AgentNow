from langchain_core.messages import AIMessageChunk

from app.agent.streaming import _reasoning_delta


def test_reasoning_delta_reads_chat_completions_kwargs() -> None:
    chunk = AIMessageChunk(content="", additional_kwargs={"reasoning_content": "先想一步"})
    assert _reasoning_delta(chunk) == "先想一步"


def test_reasoning_delta_reads_responses_summary_blocks() -> None:
    chunk = AIMessageChunk(
        content=[
            {
                "type": "reasoning",
                "summary": [{"type": "summary_text", "text": "用户要求解释递归。"}],
            }
        ]
    )
    assert "递归" in _reasoning_delta(chunk)
