"""SQLite schema, connection, and migrations."""

from __future__ import annotations

import sqlite3
from pathlib import Path

SCHEMA = """
PRAGMA journal_mode=WAL;
PRAGMA foreign_keys=ON;

CREATE TABLE IF NOT EXISTS agents (
  id TEXT PRIMARY KEY,
  role TEXT NOT NULL,
  room_id TEXT NOT NULL,
  model TEXT NOT NULL,
  seed INTEGER NOT NULL,
  created_tick INTEGER NOT NULL
);

CREATE TABLE IF NOT EXISTS rooms (
  id TEXT PRIMARY KEY,
  name TEXT NOT NULL,
  description TEXT,
  instrumented INTEGER NOT NULL DEFAULT 1,
  tick_created INTEGER NOT NULL
);

CREATE TABLE IF NOT EXISTS objects (
  id TEXT PRIMARY KEY,
  room_id TEXT NOT NULL,
  kind TEXT NOT NULL,
  state TEXT NOT NULL,
  tick_created INTEGER NOT NULL,
  tick_updated INTEGER NOT NULL
);

CREATE TABLE IF NOT EXISTS messages (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  channel TEXT NOT NULL,
  scope TEXT NOT NULL,
  room_id TEXT,
  sender TEXT NOT NULL,
  recipient TEXT,
  body TEXT NOT NULL,
  tick INTEGER NOT NULL,
  delivered INTEGER NOT NULL DEFAULT 0
);

CREATE TABLE IF NOT EXISTS inbox (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  message_id INTEGER NOT NULL,
  agent_id TEXT NOT NULL,
  tick INTEGER NOT NULL
);

CREATE TABLE IF NOT EXISTS codex (
  address TEXT PRIMARY KEY,
  agent_id TEXT NOT NULL,
  body TEXT NOT NULL,
  confidence REAL NOT NULL,
  source TEXT NOT NULL,
  tick INTEGER NOT NULL
);

CREATE TABLE IF NOT EXISTS hearsay (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  agent_id TEXT NOT NULL,
  body TEXT NOT NULL,
  embedding BLOB,
  confidence REAL NOT NULL,
  tick INTEGER NOT NULL
);

CREATE TABLE IF NOT EXISTS macros (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  agent_id TEXT NOT NULL,
  trigger TEXT NOT NULL,
  action TEXT NOT NULL,
  codex_address TEXT NOT NULL,
  enabled INTEGER NOT NULL DEFAULT 1
);

CREATE TABLE IF NOT EXISTS favorites (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  agent_id TEXT NOT NULL,
  criterion TEXT NOT NULL,
  candidate_set TEXT NOT NULL,
  chosen_address TEXT NOT NULL,
  reason TEXT NOT NULL,
  tick INTEGER NOT NULL,
  seed INTEGER NOT NULL
);

CREATE TABLE IF NOT EXISTS visits (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  agent_id TEXT NOT NULL,
  target_address TEXT NOT NULL,
  response TEXT NOT NULL,
  tick INTEGER NOT NULL,
  seed INTEGER NOT NULL
);

CREATE TABLE IF NOT EXISTS tick_log (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  tick INTEGER NOT NULL,
  agent_id TEXT NOT NULL,
  phase TEXT NOT NULL,
  tokens_in INTEGER,
  tokens_out INTEGER,
  summary TEXT,
  seed INTEGER NOT NULL
);

CREATE TABLE IF NOT EXISTS writings (
  address TEXT PRIMARY KEY,
  title TEXT,
  body TEXT NOT NULL,
  author_agent TEXT,
  room_id TEXT,
  tick_imported INTEGER NOT NULL
);

CREATE INDEX IF NOT EXISTS idx_messages_pending ON messages(delivered, tick);
CREATE INDEX IF NOT EXISTS idx_tick_log_tick ON tick_log(tick);
CREATE INDEX IF NOT EXISTS idx_favorites_agent ON favorites(agent_id, tick);
CREATE INDEX IF NOT EXISTS idx_inbox_agent ON inbox(agent_id, tick);

CREATE TRIGGER IF NOT EXISTS macros_codex_fk_insert
BEFORE INSERT ON macros
BEGIN
  SELECT CASE
    WHEN NEW.codex_address NOT LIKE 'codex:%'
      THEN RAISE(ABORT, 'macro codex_address must be a codex address')
    WHEN NOT EXISTS (SELECT 1 FROM codex WHERE address = NEW.codex_address)
      THEN RAISE(ABORT, 'macro codex_address not in codex')
  END;
END;

CREATE TRIGGER IF NOT EXISTS macros_codex_fk_update
BEFORE UPDATE OF codex_address ON macros
BEGIN
  SELECT CASE
    WHEN NEW.codex_address NOT LIKE 'codex:%'
      THEN RAISE(ABORT, 'macro codex_address must be a codex address')
    WHEN NOT EXISTS (SELECT 1 FROM codex WHERE address = NEW.codex_address)
      THEN RAISE(ABORT, 'macro codex_address not in codex')
  END;
END;

CREATE TRIGGER IF NOT EXISTS favorites_immutable
BEFORE UPDATE ON favorites
BEGIN
  SELECT RAISE(ABORT, 'favorites rows are immutable');
END;
"""


def connect(db_path: str | Path) -> sqlite3.Connection:
    path = Path(db_path)
    if path.parent and str(path.parent) not in ("", "."):
        path.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(str(path))
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA journal_mode=WAL")
    conn.execute("PRAGMA foreign_keys=ON")
    conn.executescript(SCHEMA)
    conn.commit()
    return conn


def inference_seed(agent_seed: int, tick: int, mode_index: int) -> int:
    return int(agent_seed) + int(tick) * 1000 + int(mode_index)
