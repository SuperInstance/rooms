"""Line-counted room screen."""

from __future__ import annotations

import sqlite3

from rooms import addresses
from rooms.channels import inbox_for


def render_screen(conn: sqlite3.Connection, agent_id: str, max_lines: int = 12) -> str:
    agent_id = addresses.agent(agent_id)
    agent = conn.execute("SELECT * FROM agents WHERE id = ?", (agent_id,)).fetchone()
    if agent is None:
        raise ValueError(f"unknown agent {agent_id}")
    room = conn.execute("SELECT * FROM rooms WHERE id = ?", (agent["room_id"],)).fetchone()
    lines = [
        f"room: {agent['room_id']}",
        f"name: {room['name'] if room else ''}",
        f"instrumented: {room['instrumented'] if room else 1}",
    ]
    desc = (room["description"] or "") if room else ""
    if desc:
        lines.append(desc.splitlines()[0][:120])
    objects = conn.execute(
        "SELECT id, kind FROM objects WHERE room_id = ? ORDER BY id",
        (agent["room_id"],),
    ).fetchall()
    for obj in objects:
        lines.append(f"object {obj['id']} ({obj['kind']})")
    for msg in inbox_for(conn, agent_id)[-4:]:
        lines.append(f"{msg['channel']} from {msg['sender']}: {msg['body'][:80]}")
    clipped = lines[:max_lines]
    clipped.append(f"lines: {len(clipped)}")
    return "\n".join(clipped)
