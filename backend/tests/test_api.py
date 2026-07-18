import pytest
from fastapi.testclient import TestClient


@pytest.fixture()
def client(tmp_path, monkeypatch):
    monkeypatch.setenv("KNIGHT_DB", str(tmp_path / "test.sqlite"))
    monkeypatch.delenv("OPENAI_API_KEY", raising=False)
    from app.main import app
    from app.api.routes import GAMES
    GAMES.clear()
    return TestClient(app)


def new_pvb(client, **overrides):
    body = {"mode": "pvb", "seed": 42, **overrides}
    resp = client.post("/game/new", json=body)
    assert resp.status_code == 200, resp.text
    return resp.json()


def new_bvb(client, **overrides):
    body = {"mode": "bvb", "p1_engine": "greedy", "p2_engine": "greedy", "seed": 42,
            "depth": 2, "time_limit_ms": 500, **overrides}
    resp = client.post("/game/new", json=body)
    assert resp.status_code == 200, resp.text
    return resp.json()


# ---------------------------------------------------------------- creation

def test_new_game_pvb_initial_state(client):
    state = new_pvb(client)
    assert state["mode"] == "pvb"
    assert state["current"] == 1
    assert state["current_is_bot"] is False
    assert state["engines"] == {"2": "alphabeta"}
    assert len(state["board"]) == 10
    assert len(state["legal_moves"]) == 10          # full home row at start
    assert all(m["pos"][0] == 0 for m in state["legal_moves"])
    assert state["finished"] is False


def test_new_game_invalid_mode_rejected(client):
    assert client.post("/game/new", json={"mode": "xxx"}).status_code == 422


def test_new_game_invalid_engine_rejected(client):
    resp = client.post("/game/new", json={"mode": "bvb", "p1_engine": "stockfish"})
    assert resp.status_code == 400


def test_get_unknown_game_404(client):
    assert client.get("/game/nope").status_code == 404


# ---------------------------------------------------------------- moves

def test_human_move_by_notation_and_coords(client):
    state = new_pvb(client)
    dest = state["legal_moves"][0]
    resp = client.post(f"/game/{state['game_id']}/move", json={"to": dest["notation"]})
    assert resp.status_code == 200
    after = resp.json()
    assert after["ply"] == 1
    assert after["last_move"]["notation"] == dest["notation"]
    assert after["scores"]["1"] == dest["value"]
    # bot's turn now
    assert after["current"] == 2 and after["current_is_bot"] is True


def test_illegal_move_rejected_400(client):
    state = new_pvb(client)
    resp = client.post(f"/game/{state['game_id']}/move", json={"to": "E5"})
    assert resp.status_code == 400


def test_malformed_destination_rejected_400(client):
    state = new_pvb(client)
    resp = client.post(f"/game/{state['game_id']}/move", json={"to": "Z99"})
    assert resp.status_code == 400


def test_move_on_bots_turn_rejected_409(client):
    state = new_pvb(client)
    dest = state["legal_moves"][0]["notation"]
    client.post(f"/game/{state['game_id']}/move", json={"to": dest})
    resp = client.post(f"/game/{state['game_id']}/move", json={"to": "A1"})
    assert resp.status_code == 409


def test_bot_move_returns_move_and_metrics(client):
    state = new_pvb(client, depth=2, time_limit_ms=500)
    client.post(f"/game/{state['game_id']}/move", json={"to": state["legal_moves"][0]["notation"]})
    resp = client.post(f"/game/{state['game_id']}/bot-move")
    assert resp.status_code == 200
    data = resp.json()
    assert data["bot"]["player"] == 2
    assert data["bot"]["metrics"]["engine"] == "alphabeta"
    assert data["bot"]["metrics"]["nodes"] > 0
    assert data["ply"] == 2


def test_bot_move_on_human_turn_rejected_409(client):
    state = new_pvb(client)
    resp = client.post(f"/game/{state['game_id']}/bot-move")
    assert resp.status_code == 409


def test_bvb_full_game_via_bot_moves(client):
    state = new_bvb(client)
    game_id = state["game_id"]
    for _ in range(120):
        resp = client.post(f"/game/{game_id}/bot-move")
        if resp.status_code == 409:      # finished
            break
        assert resp.status_code == 200
        if resp.json()["finished"]:
            break
    final = client.get(f"/game/{game_id}").json()
    assert final["finished"] is True
    assert final["blocked"] == {"1": True, "2": True}


# ---------------------------------------------------------------- analyze

def test_analyze_before_placement_409(client):
    state = new_pvb(client)
    resp = client.post(f"/game/{state['game_id']}/analyze", json={"algorithm": "bfs", "target": 50})
    assert resp.status_code == 409


def test_analyze_single_algorithm(client):
    state = new_pvb(client)
    client.post(f"/game/{state['game_id']}/move", json={"to": state["legal_moves"][0]["notation"]})
    client.post(f"/game/{state['game_id']}/bot-move")
    resp = client.post(f"/game/{state['game_id']}/analyze", json={"algorithm": "astar", "target": 60})
    assert resp.status_code == 200
    data = resp.json()
    assert len(data["results"]) == 1
    result = data["results"][0]
    assert result["algorithm"] == "astar"
    assert result["status"] == "solved"
    assert result["path_notation"][0]  # starts at knight position


def test_analyze_all_runs_six_solvers(client):
    state = new_pvb(client)
    client.post(f"/game/{state['game_id']}/move", json={"to": state["legal_moves"][0]["notation"]})
    client.post(f"/game/{state['game_id']}/bot-move")
    resp = client.post(f"/game/{state['game_id']}/analyze", json={"algorithm": "all", "target": 40})
    assert resp.status_code == 200
    results = resp.json()["results"]
    assert sorted(r["algorithm"] for r in results) == sorted(
        ["bfs", "dfs", "astar", "idastar", "rbfs", "smastar"]
    )
    for r in results:
        assert {"generated", "expanded", "peak_memory", "time_ms", "status"} <= set(r)


def test_analyze_unknown_algorithm_400(client):
    state = new_pvb(client)
    client.post(f"/game/{state['game_id']}/move", json={"to": state["legal_moves"][0]["notation"]})
    resp = client.post(f"/game/{state['game_id']}/analyze", json={"algorithm": "dijkstra"})
    assert resp.status_code == 400


# ---------------------------------------------------------------- chat & stats

def test_chat_without_key_reports_disabled(client):
    state = new_pvb(client)
    resp = client.post(f"/game/{state['game_id']}/chat", json={"message": "muevete a G2"})
    assert resp.status_code == 200
    data = resp.json()
    assert data["disabled"] is True
    assert data["moved"] is False
    assert "state" in data


def test_stats_aggregates_moves_and_solvers(client):
    state = new_bvb(client)
    game_id = state["game_id"]
    client.post(f"/game/{game_id}/bot-move")
    client.post(f"/game/{game_id}/bot-move")
    client.post(f"/game/{game_id}/analyze", json={"algorithm": "bfs", "target": 30})
    stats = client.get("/stats").json()
    assert stats["games"]["total"] >= 1
    engines = {e["engine"] for e in stats["engines"]}
    assert "greedy" in engines
    solvers = {s["algorithm"] for s in stats["solvers"]}
    assert "bfs" in solvers


def test_health(client):
    assert client.get("/health").json() == {"status": "ok"}
