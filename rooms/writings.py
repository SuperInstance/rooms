"""Import writings and strip attribution before any prompt can see them."""

from __future__ import annotations

import re
import sqlite3
from pathlib import Path

from rooms import addresses

ATTRIBUTION_LINE = re.compile(
    r"^\s*(\*|_)?\s*(by|author|written by)\b.*$",
    re.IGNORECASE,
)


def strip_attribution(text: str) -> str:
    if text.startswith("---"):
        end = text.find("\n---", 3)
        if end != -1:
            text = text[end + 4 :]
    kept = []
    for line in text.splitlines():
        if ATTRIBUTION_LINE.match(line):
            continue
        kept.append(line)
    return "\n".join(kept).strip() + "\n"


def import_dir(
    conn: sqlite3.Connection,
    directory: str | Path,
    tick: int = 0,
    room_id: str | None = None,
) -> list[str]:
    root = Path(directory)
    imported: list[str] = []
    for path in sorted(root.rglob("*.md")):
        rel = path.relative_to(root).as_posix()
        if rel.endswith(".md"):
            rel = rel[: -len(".md")]
        addr = addresses.writings(rel)
        raw = path.read_text(encoding="utf-8")
        body = strip_attribution(raw)
        title = path.stem
        conn.execute(
            """INSERT OR REPLACE INTO writings(address, title, body, author_agent, room_id, tick_imported)
               VALUES (?, ?, ?, NULL, ?, ?)""",
            (addr, title, body, room_id, tick),
        )
        imported.append(addr)
    conn.commit()
    return imported


def store_writing(
    conn: sqlite3.Connection,
    path: str,
    body: str,
    tick: int,
    author_agent: str | None = None,
    room_id: str | None = None,
    title: str | None = None,
) -> str:
    addr = addresses.writings(path)
    conn.execute(
        """INSERT OR REPLACE INTO writings(address, title, body, author_agent, room_id, tick_imported)
           VALUES (?, ?, ?, ?, ?, ?)""",
        (addr, title or path, strip_attribution(body), author_agent, room_id, tick),
    )
    conn.commit()
    return addr
