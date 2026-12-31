import asyncio
from pathlib import Path

from rooms import db
from rooms.tick import RunConfig, run_ticks
from tests.conftest import seed_world


def test_schema_and_ten_tick_stub(tmp_path: Path) -> None:
    conn = db.connect(tmp_path / "m0.db")
    seed_world(conn)
    conn.execute(
        "INSERT INTO agents(id, role, room_id, model, seed, created_tick) VALUES (?,?,?,?,?,0)",
        ("agent:a", "player", "room:studio", "stub", 1),
    )
    conn.execute(
        "INSERT INTO agents(id, role, room_id, model, seed, created_tick) VALUES (?,?,?,?,?,0)",
        ("agent:b", "player", "room:studio", "stub", 2),
    )
    conn.commit()
    cfg = RunConfig(db_path=str(tmp_path / "m0.db"), max_ticks=10, max_calls=2, max_tokens=64, stub=True)
    asyncio.run(run_ticks(conn, cfg))
    n = conn.execute("SELECT COUNT(*) FROM tick_log").fetchone()[0]
    assert n == 20
    mode = conn.execute("PRAGMA journal_mode").fetchone()[0]
    assert str(mode).lower() == "wal"
