import pytest

from rooms import commands, judge
from rooms.writings import store_writing
from tests.conftest import seed_world


def _agent(conn, agent_id="agent:a", room="room:studio"):
    conn.execute(
        "INSERT INTO agents(id, role, room_id, model, seed, created_tick) VALUES (?,?,?,?,?,0)",
        (agent_id, "player", room, "mock", 7),
    )
    conn.commit()


def test_favorite_writes_queryable_row(conn, mock_llm) -> None:
    seed_world(conn)
    _agent(conn)
    store_writing(conn, "piece-a", "alpha text", tick=0, room_id="room:studio")
    store_writing(conn, "piece-b", "beta text", tick=0, room_id="room:studio")
    row = commands.favorite(
        conn,
        mock_llm,
        "agent:a",
        "which would you leave for the next agent who lands here with three lines of budget left",
        ["writings:piece-a", "writings:piece-b"],
        tick=1,
        shuffle_seed=1,
    )
    assert row["chosen_address"] in ("writings:piece-a", "writings:piece-b")
    assert row["reason"]
    assert row["seed"] == 7 + 1 * 1000 + 4
    found = conn.execute(
        "SELECT chosen_address FROM favorites WHERE agent_id = 'agent:a'"
    ).fetchone()
    assert found["chosen_address"] == row["chosen_address"]


def test_visit_records_seed(conn, mock_llm) -> None:
    seed_world(conn)
    _agent(conn)
    store_writing(conn, "piece-a", "alpha text", tick=0, room_id="room:studio")
    row = commands.visit(conn, mock_llm, "agent:a", "writings:piece-a", tick=2)
    assert row["seed"] == 7 + 2 * 1000 + 5
    assert row["response"]


def test_noninstrumented_room_refuses_criterion(conn) -> None:
    seed_world(conn)
    _agent(conn, room="room:tap")
    with pytest.raises(judge.JudgeError):
        judge.record_visit(
            conn,
            "agent:a",
            "room:tap",
            "looked around",
            tick=1,
            seed=1,
            criterion="score this visit",
        )
