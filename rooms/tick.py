"""Shared tick scheduler."""

from __future__ import annotations

import sqlite3
from dataclasses import dataclass

from rooms.agents import Budget, load_agent
from rooms.channels import deliver_messages
from rooms.llm import LLMClient


@dataclass
class RunConfig:
    db_path: str
    max_ticks: int
    max_calls: int
    max_tokens: int
    stub: bool = False
    llm: LLMClient | None = None


def allocate_budgets(conn: sqlite3.Connection, max_calls: int, max_tokens: int) -> dict[str, Budget]:
    agents = conn.execute("SELECT id FROM agents ORDER BY id").fetchall()
    return {row["id"]: Budget(max_calls, max_tokens) for row in agents}


def active_agents(conn: sqlite3.Connection) -> list[sqlite3.Row]:
    return conn.execute("SELECT * FROM agents ORDER BY id").fetchall()


async def run_ticks(conn: sqlite3.Connection, config: RunConfig) -> int:
    tick = conn.execute("SELECT COALESCE(MAX(tick), 0) FROM tick_log").fetchone()[0]
    ran = 0
    limit = config.max_ticks
    while True:
        if limit and ran >= limit:
            break
        tick += 1
        budgets = allocate_budgets(conn, config.max_calls, config.max_tokens)
        for row in active_agents(conn):
            agent = load_agent(row, stub=config.stub)
            await agent.run_phase(conn, tick, budgets[row["id"]], config.llm)
        deliver_messages(conn, tick)
        ran += 1
        if limit and ran >= limit:
            break
    return tick
