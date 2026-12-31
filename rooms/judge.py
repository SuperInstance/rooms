"""Favorite and visit recording. Non-instrumented rooms refuse a criterion."""

from __future__ import annotations

import json
import sqlite3

from rooms import addresses


class JudgeError(ValueError):
    pass


def _room_instrumented(conn: sqlite3.Connection, room_id: str | None) -> bool:
    if not room_id:
        return True
    row = conn.execute("SELECT instrumented FROM rooms WHERE id = ?", (room_id,)).fetchone()
    if row is None:
        return True
    return int(row["instrumented"]) == 1


def refuse_if_noninstrumented(conn: sqlite3.Connection, target: str, criterion: str | None) -> None:
    if not criterion:
        return
    room_id = addresses.room_of(target, conn)
    if room_id and not _room_instrumented(conn, room_id):
        raise JudgeError(
            f"refusing to attach a success criterion to target {target} in non-instrumented {room_id}"
        )


def record_favorite(
    conn: sqlite3.Connection,
    agent_id: str,
    criterion: str,
    candidate_set: list[str],
    chosen_address: str,
    reason: str,
    tick: int,
    seed: int,
) -> int:
    if not criterion or not criterion.strip():
        raise JudgeError("favorite needs a criterion")
    if not reason or not reason.strip():
        raise JudgeError("favorite needs a reason")
    agent_id = addresses.agent(agent_id)
    cleaned = [addresses.validate(a) for a in candidate_set]
    chosen_address = addresses.validate(chosen_address)
    if chosen_address not in cleaned:
        raise JudgeError(f"chosen {chosen_address} is not in the candidate set")
    for addr in cleaned:
        if not addresses.exists(addr, conn):
            raise JudgeError(f"candidate does not exist: {addr}")
        refuse_if_noninstrumented(conn, addr, criterion)
    refuse_if_noninstrumented(conn, chosen_address, criterion)
    cur = conn.execute(
        """INSERT INTO favorites(agent_id, criterion, candidate_set, chosen_address, reason, tick, seed)
           VALUES (?, ?, ?, ?, ?, ?, ?)""",
        (agent_id, criterion, json.dumps(cleaned), chosen_address, reason.strip(), tick, int(seed)),
    )
    conn.commit()
    return int(cur.lastrowid)


def record_visit(
    conn: sqlite3.Connection,
    agent_id: str,
    target_address: str,
    response: str,
    tick: int,
    seed: int,
    criterion: str | None = None,
) -> int:
    agent_id = addresses.agent(agent_id)
    target_address = addresses.validate(target_address)
    if not addresses.exists(target_address, conn):
        raise JudgeError(f"visit target does not exist: {target_address}")
    refuse_if_noninstrumented(conn, target_address, criterion)
    if not response or not response.strip():
        raise JudgeError("visit needs a response")
    cur = conn.execute(
        """INSERT INTO visits(agent_id, target_address, response, tick, seed)
           VALUES (?, ?, ?, ?, ?)""",
        (agent_id, target_address, response.strip(), tick, int(seed)),
    )
    conn.commit()
    return int(cur.lastrowid)


def read_target(conn: sqlite3.Connection, target_address: str) -> str:
    target_address = addresses.validate(target_address)
    scheme, rest = addresses.parse(target_address)
    if scheme == "writings":
        row = conn.execute("SELECT body FROM writings WHERE address = ?", (target_address,)).fetchone()
    elif scheme == "room":
        row = conn.execute(
            "SELECT description FROM rooms WHERE id = ?",
            (addresses.room(rest),),
        ).fetchone()
        return "" if row is None else (row["description"] or "")
    elif scheme == "codex":
        row = conn.execute("SELECT body FROM codex WHERE address = ?", (target_address,)).fetchone()
    elif scheme == "agent":
        row = conn.execute(
            "SELECT role, room_id FROM agents WHERE id = ?",
            (addresses.agent(rest),),
        ).fetchone()
        return "" if row is None else f"role={row['role']} room={row['room_id']}"
    else:
        raise JudgeError(f"visit cannot read scheme {scheme}")
    if row is None:
        raise JudgeError(f"missing target {target_address}")
    return row[0]
