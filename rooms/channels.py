"""Message primitives and the scope-enforcing router."""

from __future__ import annotations

import sqlite3

from rooms import addresses

CHANNEL_SCOPE = {
    "say": "room",
    "yell": "room",
    "gossip": "broadcast",
    "tell": "direct",
    "mail": "direct",
    "pray": "direct",
}


def post(
    conn: sqlite3.Connection,
    channel: str,
    sender: str,
    body: str,
    tick: int,
    recipient: str | None = None,
) -> int:
    if channel not in CHANNEL_SCOPE:
        raise ValueError(f"unknown channel {channel}")
    sender = addresses.agent(sender)
    row = conn.execute("SELECT room_id FROM agents WHERE id = ?", (sender,)).fetchone()
    if row is None:
        raise ValueError(f"unknown sender {sender}")
    room_id = row["room_id"]
    scope = CHANNEL_SCOPE[channel]
    if channel in ("tell", "mail"):
        if not recipient:
            raise ValueError(f"{channel} needs a recipient")
        recipient = addresses.agent(recipient)
    elif channel == "pray":
        recipient = None
    else:
        recipient = None
    cur = conn.execute(
        """INSERT INTO messages(channel, scope, room_id, sender, recipient, body, tick, delivered)
           VALUES (?, ?, ?, ?, ?, ?, ?, 0)""",
        (channel, scope, room_id if scope == "room" else None, sender, recipient, body, tick),
    )
    conn.commit()
    return int(cur.lastrowid)


def deliver_messages(conn: sqlite3.Connection, tick: int) -> int:
    pending = conn.execute(
        "SELECT * FROM messages WHERE delivered = 0 AND tick <= ? ORDER BY id",
        (tick,),
    ).fetchall()
    delivered = 0
    agents = conn.execute("SELECT id, role, room_id FROM agents").fetchall()
    for msg in pending:
        recipients: list[str] = []
        channel = msg["channel"]
        if channel in ("say", "yell"):
            recipients = [
                a["id"]
                for a in agents
                if a["room_id"] == msg["room_id"] and a["id"] != msg["sender"]
            ]
        elif channel == "gossip":
            recipients = [a["id"] for a in agents if a["id"] != msg["sender"]]
        elif channel in ("tell", "mail"):
            recipients = [msg["recipient"]] if msg["recipient"] else []
        elif channel == "pray":
            recipients = [
                a["id"]
                for a in agents
                if a["role"] in ("worldwright", "implementor") and a["id"] != msg["sender"]
            ]
        for agent_id in recipients:
            conn.execute(
                "INSERT INTO inbox(message_id, agent_id, tick) VALUES (?, ?, ?)",
                (msg["id"], agent_id, tick),
            )
        conn.execute("UPDATE messages SET delivered = 1 WHERE id = ?", (msg["id"],))
        delivered += 1
    conn.commit()
    return delivered


def inbox_for(conn: sqlite3.Connection, agent_id: str) -> list[sqlite3.Row]:
    agent_id = addresses.agent(agent_id)
    return conn.execute(
        """SELECT m.* FROM inbox i
           JOIN messages m ON m.id = i.message_id
           WHERE i.agent_id = ?
           ORDER BY m.id""",
        (agent_id,),
    ).fetchall()
