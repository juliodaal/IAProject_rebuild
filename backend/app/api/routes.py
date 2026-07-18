"""REST layer. Games live in an in-memory registry; every move and solver run
is logged to SQLite for /stats."""

import uuid
from dataclasses import dataclass, field

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field

from ..ai import bots, minimax, search
from ..data import store
from ..engine.board import find_value, remaining_values, set_cell
from ..engine.game import GameState, current_legal_moves, new_game, play
from ..engine.notation import parse_notation, to_notation
from ..engine.rules import IllegalMove, doubles_on_board, is_double
from ..llm import chat as llm_chat

router = APIRouter()

MODES = ("pvb", "bvb")


@dataclass
class GameSession:
    id: str
    mode: str
    state: GameState
    engines: dict = field(default_factory=dict)   # player -> engine name (None = human)
    depth: int = minimax.DEFAULT_DEPTH
    time_limit_ms: int = minimax.DEFAULT_TIME_LIMIT_MS
    logged_end: bool = False


GAMES: dict[str, GameSession] = {}


# ---------------------------------------------------------------- schemas

class NewGameBody(BaseModel):
    mode: str = Field(pattern="^(pvb|bvb)$")
    p1_engine: str | None = None     # pvb: ignored (human); bvb: default alphabeta
    p2_engine: str | None = "alphabeta"
    depth: int = Field(default=minimax.DEFAULT_DEPTH, ge=1, le=10)
    time_limit_ms: int = Field(default=minimax.DEFAULT_TIME_LIMIT_MS, ge=100, le=10_000)
    seed: int | None = None


class MoveBody(BaseModel):
    to: str | list[int]
    erase_double: int | None = None


class AnalyzeBody(BaseModel):
    algorithm: str = "all"           # bfs|dfs|astar|idastar|rbfs|smastar|all
    target: int = Field(default=100, ge=1)
    heuristic: str = Field(default="h1", pattern="^(h1|h2)$")
    depth_limit: int = Field(default=search.DEFAULT_DEPTH_LIMIT, ge=1)
    memory_limit: int = Field(default=search.DEFAULT_MEMORY_LIMIT, ge=10)


class ChatBody(BaseModel):
    message: str = Field(min_length=1, max_length=2000)


# ---------------------------------------------------------------- helpers

def _session(game_id: str) -> GameSession:
    session = GAMES.get(game_id)
    if session is None:
        raise HTTPException(status_code=404, detail="game not found")
    return session


def _parse_dest(to) -> tuple[int, int]:
    try:
        if isinstance(to, str):
            return parse_notation(to)
        if isinstance(to, (list, tuple)) and len(to) == 2:
            return (int(to[0]), int(to[1]))
    except (ValueError, TypeError):
        pass
    raise HTTPException(status_code=400, detail=f"invalid destination: {to!r}")


def state_view(session: GameSession) -> dict:
    state = session.state
    legal = current_legal_moves(state)
    last = state.last_move
    return {
        "game_id": session.id,
        "mode": session.mode,
        "engines": {str(p): e for p, e in session.engines.items()},
        "board": [[v for v in row] for row in state.board],
        "scores": {"1": state.score(1), "2": state.score(2)},
        "current": state.current,
        "current_is_bot": session.engines.get(state.current) is not None,
        "blocked": {"1": state.is_blocked(1), "2": state.is_blocked(2)},
        "finished": state.finished,
        "winner": state.winner,
        "ply": state.ply,
        "legal_moves": [
            {
                "pos": list(pos),
                "notation": to_notation(pos),
                "value": state.board[pos[0]][pos[1]],
                "is_double": is_double(state.board[pos[0]][pos[1]]),
            }
            for pos in legal
        ],
        "doubles_on_board": sorted(
            (v for _, _, v in doubles_on_board(state.board)), reverse=True
        ),
        "last_move": None if last is None else {
            "player": last.player,
            "to": list(last.to),
            "notation": to_notation(last.to),
            "gained": last.gained,
            "erased": list(last.erased) if last.erased else None,
            "erased_value": last.erased_value,
            "vacated": list(last.vacated) if last.vacated else None,
        },
    }


def _log_if_finished(session: GameSession):
    if session.state.finished and not session.logged_end:
        session.logged_end = True
        store.log_game_end(
            session.id,
            session.state.winner,
            session.state.score(1),
            session.state.score(2),
        )


def _apply_and_log(session: GameSession, dest, erase_double, engine, metrics):
    try:
        session.state = play(session.state, dest, erase_double)
    except IllegalMove as exc:
        raise HTTPException(status_code=400, detail=str(exc))
    last = session.state.last_move
    store.log_move(
        session.id,
        ply=session.state.ply,
        player=last.player,
        dest=to_notation(last.to),
        gained=last.gained,
        erased_value=last.erased_value,
        engine=engine,
        metrics=metrics,
    )
    _log_if_finished(session)


# ---------------------------------------------------------------- endpoints

@router.post("/game/new")
def create_game(body: NewGameBody):
    engines: dict[int, str | None] = {}
    if body.mode == "pvb":
        engines = {2: body.p2_engine or "alphabeta"}
    else:
        engines = {1: body.p1_engine or "alphabeta", 2: body.p2_engine or "alphabeta"}
    for engine in engines.values():
        if engine not in bots.ENGINES:
            raise HTTPException(status_code=400, detail=f"unknown engine {engine!r}")
    session = GameSession(
        id=uuid.uuid4().hex[:12],
        mode=body.mode,
        state=new_game(seed=body.seed),
        engines=engines,
        depth=body.depth,
        time_limit_ms=body.time_limit_ms,
    )
    GAMES[session.id] = session
    store.log_game_start(
        session.id, session.mode,
        engines.get(1), engines.get(2),
    )
    return state_view(session)


@router.get("/game/{game_id}")
def get_game(game_id: str):
    return state_view(_session(game_id))


@router.post("/game/{game_id}/move")
def human_move(game_id: str, body: MoveBody):
    session = _session(game_id)
    if session.state.finished:
        raise HTTPException(status_code=409, detail="game is over")
    if session.engines.get(session.state.current) is not None:
        raise HTTPException(
            status_code=409,
            detail=f"it is the bot's turn (player {session.state.current}); call bot-move",
        )
    dest = _parse_dest(body.to)
    _apply_and_log(session, dest, body.erase_double, engine=None, metrics=None)
    return state_view(session)


@router.post("/game/{game_id}/bot-move")
def bot_move(game_id: str):
    session = _session(game_id)
    if session.state.finished:
        raise HTTPException(status_code=409, detail="game is over")
    player = session.state.current
    engine = session.engines.get(player)
    if engine is None:
        raise HTTPException(status_code=409, detail=f"player {player} is human")
    move, metrics = bots.decide(
        engine, session.state, depth=session.depth, time_limit_ms=session.time_limit_ms
    )
    _apply_and_log(session, move, None, engine=engine, metrics=metrics)
    view = state_view(session)
    view["bot"] = {"player": player, "move": list(move), "notation": to_notation(move), "metrics": metrics}
    return view


@router.post("/game/{game_id}/analyze")
def analyze(game_id: str, body: AnalyzeBody):
    session = _session(game_id)
    algorithms = list(search.ALGORITHMS) if body.algorithm == "all" else [body.algorithm]
    for alg in algorithms:
        if alg not in search.ALGORITHMS:
            raise HTTPException(status_code=400, detail=f"unknown algorithm {alg!r}")

    state = session.state
    marker = -1 if state.current == 1 else -2
    pos = find_value(state.board, marker)
    if pos is None:
        raise HTTPException(
            status_code=409,
            detail="current player has not been placed on the board yet",
        )
    # solver's view of the board: single knight (-1), opponent is a wall
    board = state.board
    opp = find_value(board, -2 if marker == -1 else -1)
    if opp is not None:
        board = set_cell(board, *opp, None)
    if marker != search.KNIGHT:
        board = set_cell(board, *pos, search.KNIGHT)

    target = min(body.target, sum(remaining_values(board)))
    results = []
    for alg in algorithms:
        result = search.solve(
            board,
            target=target,
            algorithm=alg,
            heuristic=body.heuristic,
            depth_limit=body.depth_limit,
            memory_limit=body.memory_limit,
        ).as_dict()
        if result["path"]:
            result["path_notation"] = [to_notation(tuple(p)) for p in result["path"]]
        store.log_solver_run(session.id, target, result)
        results.append(result)
    return {"game_id": session.id, "target": target, "player": state.current, "results": results}


@router.post("/game/{game_id}/chat")
def game_chat(game_id: str, body: ChatBody):
    session = _session(game_id)

    def execute_move(dest, erase_double=None):
        _apply_and_log(session, dest, erase_double, engine="chat", metrics=None)

    reply = llm_chat.handle_message(session, body.message, execute_move)
    return {**reply, "state": state_view(session)}


@router.get("/stats")
def get_stats():
    return store.stats()
