import sqlite3

import pytest

from rooms import memory
from tests.conftest import seed_world


def test_macro_requires_codex_trigger(conn) -> None:
    seed_world(conn)
    conn.execute(
        "INSERT INTO agents(id, role, room_id, model, seed, created_tick) VALUES (?,?,?,?,?,0)",
        ("agent:a", "player", "room:studio", "stub", 1),
    )
    conn.commit()
    addr = memory.write_codex(conn, "agent:a", "chair", "a chair resolves", tick=1)
    memory.add_macro(conn, "agent:a", {"see": addr}, {"say": "chair"}, addr)
    fired = memory.fire_macros(conn, "agent:a", addr)
    assert len(fired) == 1
    hearsay = memory.write_hearsay(conn, "agent:a", "maybe a chair", tick=1)
    assert memory.fire_macros(conn, "agent:a", hearsay) == []


def test_macro_trigger_rejects_missing_codex(conn) -> None:
    seed_world(conn)
    conn.execute(
        "INSERT INTO agents(id, role, room_id, model, seed, created_tick) VALUES (?,?,?,?,?,0)",
        ("agent:a", "player", "room:studio", "stub", 1),
    )
    conn.commit()
    with pytest.raises(sqlite3.IntegrityError):
        memory.add_macro(
            conn,
            "agent:a",
            {"see": "codex:a/missing"},
            {"say": "no"},
            "codex:a/missing",
        )
