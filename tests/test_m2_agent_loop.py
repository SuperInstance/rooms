import asyncio

from rooms.agents import Budget, Player
from rooms.prompts import build_prompt
from rooms.screen import render_screen
from rooms.tick import RunConfig, run_ticks
from tests.conftest import seed_world


def test_player_observe_and_act(conn, mock_llm) -> None:
    seed_world(conn)
    conn.execute(
        "INSERT INTO agents(id, role, room_id, model, seed, created_tick) VALUES (?,?,?,?,?,0)",
        ("agent:a", "player", "room:studio", "mock", 1),
    )
    conn.execute(
        "INSERT INTO agents(id, role, room_id, model, seed, created_tick) VALUES (?,?,?,?,?,0)",
        ("agent:b", "player", "room:studio", "mock", 2),
    )
    conn.commit()
    cfg = RunConfig(db_path=":memory:", max_ticks=1, max_calls=2, max_tokens=128, stub=False, llm=mock_llm)
    asyncio.run(run_ticks(conn, cfg))
    phases = [
        r["phase"]
        for r in conn.execute(
            "SELECT phase FROM tick_log WHERE agent_id = 'agent:a' ORDER BY id"
        )
    ]
    assert "observe" in phases
    assert "act" in phases
    msgs = conn.execute("SELECT body FROM messages WHERE sender = 'agent:a'").fetchall()
    assert msgs
    screen = render_screen(conn, "agent:a")
    assert "room:studio" in screen
    prompt = build_prompt(
        {"room_id": "room:studio", "role": "player"},
        "observe",
        screen,
        Budget(2, 128).as_dict(),
    )
    blob = prompt[1]["content"]
    assert "budget" in blob
    assert "screen:" in blob
