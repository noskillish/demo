import asyncio

from messages_mcp.messenger import Config, Messenger
from messages_mcp.server import create_server


def test_exposes_three_tools_with_safety_hints(tmp_path):
    server = create_server(Messenger(Config(log_path=tmp_path / "s.jsonl"), runner=lambda s, a: "ok"))
    tools = {t.name: t for t in asyncio.run(server.list_tools())}
    assert set(tools) == {"messaging_status", "find_contact", "send_message"}
    assert tools["find_contact"].annotations.read_only_hint is True
    assert tools["send_message"].annotations.read_only_hint is False
    assert tools["send_message"].annotations.open_world_hint is True


def test_send_through_the_mcp_layer(tmp_path):
    calls = []
    server = create_server(Messenger(Config(log_path=tmp_path / "s.jsonl"), runner=lambda s, a: calls.append(a) or "ok"))
    result = asyncio.run(server.call_tool("send_message", {"to": "+45 12 34 56 78", "text": "hej"}))
    assert not result.is_error, result
    assert calls == [["+4512345678", "hej", "iMessage"]]


def test_errors_come_back_as_tool_errors(tmp_path):
    server = create_server(Messenger(Config(log_path=tmp_path / "s.jsonl", allowed=frozenset({"+1"})), runner=lambda s, a: "ok"))
    try:
        result = asyncio.run(server.call_tool("send_message", {"to": "+4512345678", "text": "hej"}))
        assert result.is_error
        text = " ".join(getattr(c, "text", "") for c in result.content)
    except Exception as exc:  # some SDK versions raise ToolError instead
        text = str(exc)
    assert "not on the allowed list" in text
