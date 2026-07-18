"""LLM game companion: OpenAI tool-calling loop.

The model can only act through three tools (get_state, get_legal_moves,
move_knight). It executes a move ONLY when the user clearly asks for one and
the destination is legal; the backend re-validates everything anyway. Without
an OPENAI_API_KEY the chat degrades gracefully and the game stays fully
playable by clicks.
"""

import json
import os

DEFAULT_MODEL = "gpt-4o-mini"   # cheap and capable enough for command interpretation
MAX_TOOL_ROUNDS = 6
HISTORY_LIMIT = 20      # messages kept per game session

SYSTEM_PROMPT = """\
You are the in-game assistant of the Knight Game, a 10x10 board game where two
knights collect cell values (symmetric rule: landing on a non-double number
erases its digit-reversed counterpart; doubles rule: landing on 11..99 erases
another double of the player's choice). Cells are named A1..J10 (column letter
+ row number, A1 is top-left).

Rules for you:
- You may ONLY interact with the game through the provided tools.
- Execute move_knight ONLY when the user clearly asks for a move (e.g. "move
  to G2", "muevete a G2", "juega B3"). Questions or hypotheticals never move.
- Users often name a destination by its VALUE instead of its cell ("move to
  59" = the legal cell currently holding 59). That IS a clear move request:
  call get_legal_moves to resolve the value to its cell, then execute
  move_knight immediately — never ask for confirmation. If no legal cell
  holds that value, refuse and list the legal options.
- If it is not the human's turn, or the destination is not in the legal moves,
  refuse and explain briefly.
- Answer in the user's language (Spanish, English, or Portuguese).
- Be concise: one or two sentences unless asked for analysis.
"""

TOOLS = [
    {
        "type": "function",
        "function": {
            "name": "get_state",
            "description": "Current game state: scores, whose turn, last move, finished/winner.",
            "parameters": {"type": "object", "properties": {}},
        },
    },
    {
        "type": "function",
        "function": {
            "name": "get_legal_moves",
            "description": "Legal destination cells for the player to move, with their values.",
            "parameters": {"type": "object", "properties": {}},
        },
    },
    {
        "type": "function",
        "function": {
            "name": "move_knight",
            "description": "Execute the human player's move to a cell in notation like G2. "
                           "Only call when the user clearly requested a move.",
            "parameters": {
                "type": "object",
                "properties": {
                    "to": {"type": "string", "description": "Destination cell, e.g. G2"},
                    "erase_double": {
                        "type": "integer",
                        "description": "When landing on a double: which other double value to erase (optional; default = highest)",
                    },
                },
                "required": ["to"],
            },
        },
    },
]


def api_key() -> str | None:
    return os.environ.get("OPENAI_API_KEY") or None


def model() -> str:
    """Chat model; CHAT_MODEL in backend/.env overrides (set by `npm run dev`
    when picking a non-OpenAI provider)."""
    return os.environ.get("CHAT_MODEL") or DEFAULT_MODEL


def _client():
    """OpenAI SDK client. OPENAI_BASE_URL switches to any OpenAI-compatible
    provider (Groq, OpenRouter, DeepSeek, ...).

    The base URL is always passed explicitly: the SDK reads OPENAI_BASE_URL
    from the environment on its own, and an EMPTY value there (a blank line in
    .env) becomes a protocol-less URL that fails every request with
    APIConnectionError."""
    from openai import OpenAI
    base_url = (os.environ.get("OPENAI_BASE_URL") or "").strip()
    return OpenAI(api_key=api_key(), base_url=base_url or "https://api.openai.com/v1")


def handle_message(session, message: str, execute_move=None) -> dict:
    """Run one chat turn. `execute_move(dest, erase_double)` applies a real
    move (provided by the API layer); returns the reply payload."""
    if api_key() is None:
        return {
            "reply": "AI chat disabled — no OpenAI API key configured. "
                     "You can still play by clicking the highlighted cells.",
            "moved": False,
            "disabled": True,
        }

    history = getattr(session, "chat_history", None)
    if history is None:
        history = []
        session.chat_history = history
    history.append({"role": "user", "content": message})
    del history[:-HISTORY_LIMIT]

    messages = [{"role": "system", "content": SYSTEM_PROMPT}, *history]
    moved = False
    try:
        client = _client()
        for _ in range(MAX_TOOL_ROUNDS):
            response = client.chat.completions.create(
                model=model(), messages=messages, tools=TOOLS,
            )
            choice = response.choices[0].message
            if not choice.tool_calls:
                reply = choice.content or ""
                history.append({"role": "assistant", "content": reply})
                return {"reply": reply, "moved": moved, "disabled": False}

            messages.append(
                {
                    "role": "assistant",
                    "content": choice.content,
                    "tool_calls": [
                        {
                            "id": tc.id,
                            "type": "function",
                            "function": {"name": tc.function.name, "arguments": tc.function.arguments},
                        }
                        for tc in choice.tool_calls
                    ],
                }
            )
            for tc in choice.tool_calls:
                result, did_move = _run_tool(session, tc, execute_move)
                moved = moved or did_move
                messages.append(
                    {"role": "tool", "tool_call_id": tc.id, "content": json.dumps(result)}
                )
        reply = "I could not finish processing that request — please try again."
        return {"reply": reply, "moved": moved, "disabled": False}
    except Exception as exc:  # network/auth errors must never break the game
        detail = str(exc).strip() or type(exc).__name__
        hint = ""
        name = type(exc).__name__
        if "Connection" in name:
            hint = " Could not reach the AI provider — check your internet/VPN and try again."
        elif "Authentication" in name or "401" in detail:
            hint = " The API key was rejected — rerun `npm run dev` to reconfigure it."
        elif "RateLimit" in name or "429" in detail:
            hint = " Rate limit or empty credit on the provider account."
        return {
            "reply": f"Chat error ({name}): {detail[:200]}.{hint}",
            "moved": moved,
            "disabled": False,
        }


def _run_tool(session, tool_call, execute_move) -> tuple[dict, bool]:
    from ..engine.game import current_legal_moves
    from ..engine.notation import parse_notation, to_notation

    name = tool_call.function.name
    try:
        args = json.loads(tool_call.function.arguments or "{}")
    except json.JSONDecodeError:
        return {"error": "invalid tool arguments"}, False

    state = session.state
    if name == "get_state":
        last = state.last_move
        return {
            "scores": {"player1": state.score(1), "player2": state.score(2)},
            "current_player": state.current,
            "current_is_bot": session.engines.get(state.current) is not None,
            "finished": state.finished,
            "winner": state.winner,
            "last_move": None if last is None else {
                "player": last.player,
                "to": to_notation(last.to),
                "gained": last.gained,
                "erased_value": last.erased_value,
            },
        }, False

    if name == "get_legal_moves":
        return {
            "player": state.current,
            "moves": [
                {"cell": to_notation(pos), "value": state.board[pos[0]][pos[1]]}
                for pos in current_legal_moves(state)
            ],
        }, False

    if name == "move_knight":
        if state.finished:
            return {"error": "the game is over"}, False
        if session.engines.get(state.current) is not None:
            return {"error": f"it is the bot's turn (player {state.current}), not the human's"}, False
        try:
            dest = parse_notation(str(args.get("to", "")))
        except ValueError as exc:
            return {"error": str(exc)}, False
        if dest not in current_legal_moves(state):
            legal = [to_notation(p) for p in current_legal_moves(state)]
            return {"error": f"{args.get('to')} is not a legal move; legal: {legal}"}, False
        if execute_move is None:
            return {"error": "move execution is not available in this context"}, False
        try:
            execute_move(dest, args.get("erase_double"))
        except Exception as exc:
            return {"error": str(exc)}, False
        last = session.state.last_move
        return {
            "ok": True,
            "moved_to": to_notation(last.to),
            "gained": last.gained,
            "erased_value": last.erased_value,
            "scores": {"player1": session.state.score(1), "player2": session.state.score(2)},
        }, True

    return {"error": f"unknown tool {name}"}, False
