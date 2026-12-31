"""Codex, hearsay, and macros."""

from __future__ import annotations

import json
import sqlite3

from rooms import addresses


def write_codex(
    conn: sqlite3.Connection,
    agent_id: str,
    key: str,
    body: str,
    tick: int,
    confidence: float = 1.0,
    source: str = "observation",
) -> str:
    addr = addresses.codex(agent_id, key)
    conn.execute(
        """INSERT OR REPLACE INTO codex(address, agent_id, body, confidence, source, tick)
           VALUES (?, ?, ?, ?, ?, ?)""",
        (addr, addresses.agent(agent_id), body, confidence, source, tick),
    )
    conn.commit()
    return addr


def write_hearsay(
    conn: sqlite3.Connection,
    agent_id: str,
    body: str,
    tick: int,
    confidence: float = 0.5,
) -> str:
    cur = conn.execute(
        """INSERT INTO hearsay(agent_id, body, embedding, confidence, tick)
           VALUES (?, ?, NULL, ?, ?)""",
        (addresses.agent(agent_id), body, confidence, tick),
    )
    conn.commit()
    return addresses.make("hearsay", str(cur.lastrowid))


def search_hearsay(conn: sqlite3.Connection, agent_id: str, keyword: str) -> list[sqlite3.Row]:
    return conn.execute(
        """SELECT * FROM hearsay
           WHERE agent_id = ? AND body LIKE ?
           ORDER BY id""",
        (addresses.agent(agent_id), f"%{keyword}%"),
    ).fetchall()


def add_macro(
    conn: sqlite3.Connection,
    agent_id: str,
    trigger: dict,
    action: dict,
    codex_address: str,
) -> str:
    addresses.validate(codex_address)
    scheme, _ = addresses.parse(codex_address)
    if scheme != "codex":
        raise ValueError("macro codex_address must be a codex address")
    cur = conn.execute(
        """INSERT INTO macros(agent_id, trigger, action, codex_address, enabled)
           VALUES (?, ?, ?, ?, 1)""",
        (
            addresses.agent(agent_id),
            json.dumps(trigger, sort_keys=True),
            json.dumps(action, sort_keys=True),
            codex_address,
        ),
    )
    conn.commit()
    return addresses.make("macro", str(cur.lastrowid))


def fire_macros(conn: sqlite3.Connection, agent_id: str, codex_address: str) -> list[sqlite3.Row]:
    """Macros fire only when the trigger address is a codex row."""
    addresses.validate(codex_address)
    scheme, _ = addresses.parse(codex_address)
    if scheme != "codex":
        return []
    if not addresses.exists(codex_address, conn):
        return []
    return conn.execute(
        """SELECT * FROM macros
           WHERE agent_id = ? AND codex_address = ? AND enabled = 1
           ORDER BY id""",
        (addresses.agent(agent_id), codex_address),
    ).fetchall()
