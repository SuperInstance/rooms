"""Single address parser and validator.

Every cross-reference in this package goes through this module.
"""

from __future__ import annotations

import sqlite3

SCHEMES = (
    "agent",
    "room",
    "obj",
    "codex",
    "hearsay",
    "writings",
    "favorite",
    "macro",
)


class AddressError(ValueError):
    pass


def parse(addr: str) -> tuple[str, str]:
    if not isinstance(addr, str) or ":" not in addr:
        raise AddressError(f"address missing scheme: {addr!r}")
    scheme, rest = addr.split(":", 1)
    if scheme not in SCHEMES:
        raise AddressError(f"unknown scheme {scheme!r} in {addr!r}")
    if not rest or rest.strip() != rest or " " in rest:
        raise AddressError(f"address path is empty or padded: {addr!r}")
    if scheme == "obj" and "/" not in rest:
        raise AddressError(f"obj address needs room/name: {addr!r}")
    if scheme == "codex" and "/" not in rest:
        raise AddressError(f"codex address needs agent/key: {addr!r}")
    return scheme, rest


def validate(addr: str) -> str:
    parse(addr)
    return addr


def make(scheme: str, rest: str) -> str:
    return validate(f"{scheme}:{rest}")


def agent(agent_id: str) -> str:
    rest = agent_id.split(":", 1)[1] if agent_id.startswith("agent:") else agent_id
    return make("agent", rest)


def room(room_id: str) -> str:
    rest = room_id.split(":", 1)[1] if room_id.startswith("room:") else room_id
    return make("room", rest)


def writings(path: str) -> str:
    rest = path.split(":", 1)[1] if path.startswith("writings:") else path
    return make("writings", rest.strip("/"))


def codex(agent_id: str, key: str) -> str:
    _, agent_rest = parse(agent(agent_id))
    return make("codex", f"{agent_rest}/{key}")


def exists(addr: str, conn: sqlite3.Connection) -> bool:
    scheme, rest = parse(addr)
    cur = conn.cursor()
    if scheme == "agent":
        row = cur.execute("SELECT 1 FROM agents WHERE id = ?", (make("agent", rest),)).fetchone()
    elif scheme == "room":
        row = cur.execute("SELECT 1 FROM rooms WHERE id = ?", (make("room", rest),)).fetchone()
    elif scheme == "obj":
        row = cur.execute("SELECT 1 FROM objects WHERE id = ?", (addr,)).fetchone()
    elif scheme == "codex":
        row = cur.execute("SELECT 1 FROM codex WHERE address = ?", (addr,)).fetchone()
    elif scheme == "hearsay":
        row = cur.execute("SELECT 1 FROM hearsay WHERE id = ?", (int(rest),)).fetchone()
    elif scheme == "writings":
        row = cur.execute("SELECT 1 FROM writings WHERE address = ?", (addr,)).fetchone()
    elif scheme == "favorite":
        row = cur.execute("SELECT 1 FROM favorites WHERE id = ?", (int(rest),)).fetchone()
    elif scheme == "macro":
        row = cur.execute("SELECT 1 FROM macros WHERE id = ?", (int(rest),)).fetchone()
    else:
        row = None
    return row is not None


def room_of(addr: str, conn: sqlite3.Connection) -> str | None:
    """Return the room id a target sits in, if the target has one."""
    scheme, rest = parse(addr)
    cur = conn.cursor()
    if scheme == "room":
        return make("room", rest)
    if scheme == "obj":
        row = cur.execute("SELECT room_id FROM objects WHERE id = ?", (addr,)).fetchone()
        return None if row is None else row[0]
    if scheme == "agent":
        row = cur.execute("SELECT room_id FROM agents WHERE id = ?", (make("agent", rest),)).fetchone()
        return None if row is None else row[0]
    if scheme == "writings":
        row = cur.execute("SELECT room_id FROM writings WHERE address = ?", (addr,)).fetchone()
        return None if row is None else row[0]
    return None
