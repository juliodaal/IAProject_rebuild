"""Tool-calling loop tests with a mocked OpenAI client — no network, no key."""

from types import SimpleNamespace

import pytest

from app.engine.game import current_legal_moves, new_game, play
from app.engine.notation import to_notation
from app.llm import chat


class FakeSession:
    """Minimal stand-in for api.routes.GameSession."""

    def __init__(self, engines=None):
        self.state = new_game(seed=42)
        self.engines = engines or {2: "alphabeta"}


def tool_call(name, arguments):
    return SimpleNamespace(
        id="call_1",
        function=SimpleNamespace(name=name, arguments=arguments),
    )


def message(content=None, tool_calls=None):
    return SimpleNamespace(
        choices=[SimpleNamespace(message=SimpleNamespace(content=content, tool_calls=tool_calls))]
    )


class FakeClient:
    """Yields scripted responses in order."""

    def __init__(self, responses):
        self._responses = list(responses)
        self.requests = []
        self.chat = SimpleNamespace(
            completions=SimpleNamespace(create=self._create)
        )

    def _create(self, **kwargs):
        self.requests.append(kwargs)
        return self._responses.pop(0)


@pytest.fixture()
def with_key(monkeypatch):
    monkeypatch.setenv("OPENAI_API_KEY", "sk-test-fake")


def make_executor(session):
    def execute(dest, erase_double=None):
        session.state = play(session.state, dest, erase_double)
    return execute


def test_empty_base_url_env_falls_back_to_openai(with_key, monkeypatch):
    """Regression: an empty OPENAI_BASE_URL in .env made every request fail
    with APIConnectionError (protocol-less URL)."""
    monkeypatch.setenv("OPENAI_BASE_URL", "")
    client = chat._client()
    assert str(client.base_url).startswith("https://api.openai.com")


def test_custom_base_url_env_is_used(with_key, monkeypatch):
    monkeypatch.setenv("OPENAI_BASE_URL", "https://api.groq.com/openai/v1")
    client = chat._client()
    assert "groq" in str(client.base_url)


def test_no_key_reports_disabled(monkeypatch):
    monkeypatch.delenv("OPENAI_API_KEY", raising=False)
    session = FakeSession()
    result = chat.handle_message(session, "muevete a G2")
    assert result["disabled"] is True
    assert result["moved"] is False


def test_move_request_executes_legal_move(with_key, monkeypatch):
    session = FakeSession()
    dest = current_legal_moves(session.state)[0]
    notation = to_notation(dest)
    fake = FakeClient([
        message(tool_calls=[tool_call("move_knight", f'{{"to": "{notation}"}}')]),
        message(content=f"Done — moved to {notation}."),
    ])
    monkeypatch.setattr(chat, "_client", lambda: fake)

    result = chat.handle_message(session, f"move to {notation}", make_executor(session))
    assert result["moved"] is True
    assert result["disabled"] is False
    assert notation in result["reply"]
    assert session.state.ply == 1
    assert session.state.last_move.to == dest
    # tool result fed back to the model
    tool_msgs = [m for m in fake.requests[1]["messages"] if m["role"] == "tool"]
    assert tool_msgs and '"ok": true' in tool_msgs[0]["content"]


def test_illegal_move_is_refused_and_not_applied(with_key, monkeypatch):
    session = FakeSession()
    fake = FakeClient([
        message(tool_calls=[tool_call("move_knight", '{"to": "E5"}')]),   # not a legal first move
        message(content="E5 is not legal; your options are on row 1."),
    ])
    monkeypatch.setattr(chat, "_client", lambda: fake)

    result = chat.handle_message(session, "move to E5", make_executor(session))
    assert result["moved"] is False
    assert session.state.ply == 0
    tool_msgs = [m for m in fake.requests[1]["messages"] if m["role"] == "tool"]
    assert "not a legal move" in tool_msgs[0]["content"]


def test_move_rejected_on_bots_turn(with_key, monkeypatch):
    session = FakeSession()
    session.state = play(session.state, current_legal_moves(session.state)[0])  # now P2 (bot)
    dest = to_notation(current_legal_moves(session.state)[0])
    fake = FakeClient([
        message(tool_calls=[tool_call("move_knight", f'{{"to": "{dest}"}}')]),
        message(content="It is the bot's turn."),
    ])
    monkeypatch.setattr(chat, "_client", lambda: fake)

    result = chat.handle_message(session, f"move to {dest}", make_executor(session))
    assert result["moved"] is False
    assert session.state.ply == 1
    tool_msgs = [m for m in fake.requests[1]["messages"] if m["role"] == "tool"]
    assert "bot's turn" in tool_msgs[0]["content"]


def test_state_and_legal_moves_tools(with_key, monkeypatch):
    session = FakeSession()
    fake = FakeClient([
        message(tool_calls=[tool_call("get_state", "{}"), tool_call("get_legal_moves", "{}")]),
        message(content="You are at the start; 10 options on row 1."),
    ])
    monkeypatch.setattr(chat, "_client", lambda: fake)

    result = chat.handle_message(session, "who is winning?", make_executor(session))
    assert result["moved"] is False
    tool_msgs = [m for m in fake.requests[1]["messages"] if m["role"] == "tool"]
    assert len(tool_msgs) == 2
    assert '"current_player": 1' in tool_msgs[0]["content"]
    assert '"moves"' in tool_msgs[1]["content"]


def test_client_error_degrades_gracefully(with_key, monkeypatch):
    session = FakeSession()

    def boom():
        raise RuntimeError("network down")

    monkeypatch.setattr(chat, "_client", boom)
    result = chat.handle_message(session, "hola", make_executor(session))
    assert result["moved"] is False
    assert "Chat error" in result["reply"]


def test_history_is_kept_and_capped(with_key, monkeypatch):
    session = FakeSession()
    fake_responses = [message(content=f"reply {i}") for i in range(15)]
    fake = FakeClient(fake_responses)
    monkeypatch.setattr(chat, "_client", lambda: fake)
    for i in range(15):
        chat.handle_message(session, f"msg {i}", make_executor(session))
    assert len(session.chat_history) <= chat.HISTORY_LIMIT + 1
    # newest exchange present
    assert session.chat_history[-1]["content"] == "reply 14"
