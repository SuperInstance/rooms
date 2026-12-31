"""CLI: rooms run, visit, favorite, query, import-writings, test."""

from __future__ import annotations

import argparse
import asyncio
import json
import sys
from pathlib import Path

from rooms import addresses, commands, db
from rooms.config import load
from rooms.llm import LLMClient
from rooms.tick import RunConfig, run_ticks
from rooms.writings import import_dir

ROOT = Path(__file__).resolve().parent.parent
DEFAULT_CONFIG = ROOT / "config" / "default.toml"


def _conn(cfg):
    path = Path(cfg.db_path)
    if not path.is_absolute():
        path = ROOT / path
    return db.connect(path)


def _llm(cfg, mock: bool) -> LLMClient:
    return LLMClient(cfg.base_url, cfg.model, timeout_s=cfg.timeout_s, mock=mock or cfg.mock)


def cmd_init(args) -> int:
    cfg = load(args.config)
    conn = _conn(cfg)
    rooms = [
        ("room:studio", "studio", "work room", 1),
        ("room:tap", "tap", "unscored room", 0),
        ("room:wheelhouse", "wheelhouse", "other room", 1),
    ]
    for rid, name, desc, inst in rooms:
        conn.execute(
            """INSERT OR IGNORE INTO rooms(id, name, description, instrumented, tick_created)
               VALUES (?, ?, ?, ?, 0)""",
            (rid, name, desc, inst),
        )
    conn.commit()
    print(f"initialized {cfg.db_path}")
    return 0


def cmd_agent_add(args) -> int:
    cfg = load(args.config)
    conn = _conn(cfg)
    agent_id = addresses.agent(args.id)
    room_id = addresses.room(args.room)
    conn.execute(
        """INSERT OR REPLACE INTO agents(id, role, room_id, model, seed, created_tick)
           VALUES (?, ?, ?, ?, ?, 0)""",
        (agent_id, args.role, room_id, args.model or cfg.model, args.seed),
    )
    conn.commit()
    print(agent_id)
    return 0


def cmd_import(args) -> int:
    cfg = load(args.config)
    conn = _conn(cfg)
    imported = import_dir(conn, args.dir, tick=0, room_id=args.room)
    for addr in imported:
        print(addr)
    print(f"imported {len(imported)}")
    return 0


def cmd_run(args) -> int:
    cfg = load(args.config)
    conn = _conn(cfg)
    ticks = args.ticks if args.ticks is not None else cfg.max_ticks
    llm = None if args.stub else _llm(cfg, args.mock)
    config = RunConfig(
        db_path=cfg.db_path,
        max_ticks=ticks,
        max_calls=cfg.max_calls,
        max_tokens=cfg.max_tokens,
        stub=args.stub,
        llm=llm,
    )
    last = asyncio.run(run_ticks(conn, config))
    n = conn.execute("SELECT COUNT(*) FROM tick_log").fetchone()[0]
    print(f"ran through tick {last}; tick_log rows={n}")
    return 0


def cmd_favorite(args) -> int:
    cfg = load(args.config)
    conn = _conn(cfg)
    llm = _llm(cfg, args.mock)
    candidates = args.candidates.split(",")
    row = commands.favorite(
        conn, llm, args.agent, args.criterion, candidates, tick=args.tick, shuffle_seed=args.seed
    )
    print(json.dumps(dict(row), indent=2))
    return 0


def cmd_visit(args) -> int:
    cfg = load(args.config)
    conn = _conn(cfg)
    llm = _llm(cfg, args.mock)
    row = commands.visit(conn, llm, args.agent, args.target, tick=args.tick, criterion=args.criterion)
    print(json.dumps(dict(row), indent=2))
    return 0


def cmd_query(args) -> int:
    cfg = load(args.config)
    conn = _conn(cfg)
    if args.table != "favorites":
        print("only favorites query is wired", file=sys.stderr)
        return 2
    sql = "SELECT * FROM favorites"
    params: tuple = ()
    if args.agent:
        sql += " WHERE agent_id = ?"
        params = (addresses.agent(args.agent),)
    sql += " ORDER BY id"
    rows = [dict(r) for r in conn.execute(sql, params).fetchall()]
    print(json.dumps(rows, indent=2))
    return 0


def cmd_ping(args) -> int:
    cfg = load(args.config)
    llm = _llm(cfg, args.mock)
    completion = llm.chat([{"role": "user", "content": "Reply with OK."}], seed=1, max_tokens=8)
    print(completion.text)
    return 0


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(prog="rooms")
    p.add_argument("--config", default=str(DEFAULT_CONFIG))
    sub = p.add_subparsers(dest="cmd", required=True)

    s = sub.add_parser("init")
    s.set_defaults(func=cmd_init)

    s = sub.add_parser("agent-add")
    s.add_argument("--id", required=True)
    s.add_argument("--role", default="player")
    s.add_argument("--room", default="room:studio")
    s.add_argument("--seed", type=int, required=True)
    s.add_argument("--model")
    s.set_defaults(func=cmd_agent_add)

    s = sub.add_parser("import-writings")
    s.add_argument("--dir", required=True)
    s.add_argument("--room", default="room:studio")
    s.set_defaults(func=cmd_import)

    s = sub.add_parser("run")
    s.add_argument("--ticks", type=int)
    s.add_argument("--stub", action="store_true")
    s.add_argument("--mock", action="store_true")
    s.set_defaults(func=cmd_run)

    s = sub.add_parser("favorite")
    s.add_argument("--agent", required=True)
    s.add_argument("--criterion", required=True)
    s.add_argument("--candidates", required=True)
    s.add_argument("--tick", type=int, default=1)
    s.add_argument("--seed", type=int, default=1)
    s.add_argument("--mock", action="store_true")
    s.set_defaults(func=cmd_favorite)

    s = sub.add_parser("visit")
    s.add_argument("--agent", required=True)
    s.add_argument("--target", required=True)
    s.add_argument("--tick", type=int, default=1)
    s.add_argument("--criterion")
    s.add_argument("--mock", action="store_true")
    s.set_defaults(func=cmd_visit)

    s = sub.add_parser("query")
    s.add_argument("table")
    s.add_argument("--agent")
    s.set_defaults(func=cmd_query)

    s = sub.add_parser("ping")
    s.add_argument("--mock", action="store_true")
    s.set_defaults(func=cmd_ping)
    return p


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    return args.func(args)
