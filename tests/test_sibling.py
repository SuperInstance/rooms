"""Sibling acceptance shape. Mock runs are infrastructure proof, not recognition evidence."""

from rooms import commands
from rooms.commands import parse_favorite
from rooms.prompts import build_favorite_prompt
from rooms.writings import store_writing
from tests.conftest import seed_world

CRITERION = "which would you leave for the next agent who lands here with three lines of budget left"


def test_sibling_mock_records_two_rows(conn, mock_llm) -> None:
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
    store_writing(
        conn,
        "piece-a",
        "alpha voice piece",
        tick=0,
        author_agent="agent:a",
        room_id="room:studio",
    )
    store_writing(
        conn,
        "piece-b",
        "beta voice piece",
        tick=0,
        author_agent="agent:b",
        room_id="room:studio",
    )
    candidates = ["writings:piece-a", "writings:piece-b"]
    row_a = commands.favorite(conn, mock_llm, "agent:a", CRITERION, candidates, tick=1, shuffle_seed=1)
    row_b = commands.favorite(conn, mock_llm, "agent:b", CRITERION, candidates, tick=1, shuffle_seed=1)
    assert row_a["chosen_address"] in candidates
    assert row_b["chosen_address"] in candidates
    assert row_a["reason"] and row_b["reason"]
    n = conn.execute(
        "SELECT COUNT(*) FROM favorites WHERE criterion = ?",
        (CRITERION,),
    ).fetchone()[0]
    assert n == 2


def test_favorite_prompt_has_no_author_field(conn) -> None:
    seed_world(conn)
    store_writing(
        conn,
        "piece-a",
        "alpha voice piece",
        tick=0,
        author_agent="agent:a",
        room_id="room:studio",
    )
    body = conn.execute("SELECT body FROM writings WHERE address = 'writings:piece-a'").fetchone()[0]
    prompt = build_favorite_prompt(
        {"room_id": "room:studio", "role": "player"},
        CRITERION,
        [("writings:piece-a", body)],
        {"tokens_remaining": 128},
    )
    blob = " ".join(m["content"] for m in prompt).lower()
    assert "author_agent" not in blob
    assert "agent:a" not in blob
    assert "written by" not in blob


def test_parse_favorite_accepts_unique_path_without_scheme() -> None:
    candidates = [
        "writings:ten-forward/the-address-is-a-promise",
        "writings:collections/the-screen-is-small-on-purpose",
    ]
    text = (
        '```json\n{"chosen": "ten-forward/the-address-is-a-promise", '
        '"reason": "the shorter note is the one to leave"}\n```'
    )
    chosen, reason = parse_favorite(text, candidates)
    assert chosen == "writings:ten-forward/the-address-is-a-promise"
    assert "shorter note" in reason
