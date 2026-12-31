from __future__ import annotations

import sqlite3
from pathlib import Path

import pytest

from rooms import db
from rooms.llm import LLMClient


@pytest.fixture
def conn(tmp_path: Path) -> sqlite3.Connection:
    return db.connect(tmp_path / "rooms.db")


@pytest.fixture
def mock_llm() -> LLMClient:
    return LLMClient("http://127.0.0.1:9/v1", "mock", mock=True)


def seed_world(conn: sqlite3.Connection) -> None:
    conn.execute(
        "INSERT INTO rooms(id, name, description, instrumented, tick_created) VALUES (?,?,?,?,0)",
        ("room:studio", "studio", "work room", 1),
    )
    conn.execute(
        "INSERT INTO rooms(id, name, description, instrumented, tick_created) VALUES (?,?,?,?,0)",
        ("room:tap", "tap", "unscored room", 0),
    )
    conn.execute(
        "INSERT INTO rooms(id, name, description, instrumented, tick_created) VALUES (?,?,?,?,0)",
        ("room:wheelhouse", "wheelhouse", "other room", 1),
    )
    conn.commit()
