"""TOML config loader."""

from __future__ import annotations

import tomllib
from dataclasses import dataclass
from pathlib import Path


@dataclass
class Config:
    base_url: str
    model: str
    timeout_s: float
    mock: bool
    max_calls: int
    max_tokens: int
    db_path: str
    max_ticks: int
    base_seed: int
    non_instrumental_rooms: list[str]


def load(path: str | Path) -> Config:
    data = tomllib.loads(Path(path).read_text(encoding="utf-8"))
    llm = data.get("llm", {})
    budget = data.get("budget", {})
    run = data.get("run", {})
    rooms = data.get("rooms", {})
    return Config(
        base_url=llm.get("base_url", "http://127.0.0.1:11434/v1"),
        model=llm.get("model", "gemma2:2b"),
        timeout_s=float(llm.get("timeout_s", 120)),
        mock=bool(llm.get("mock", False)),
        max_calls=int(budget.get("max_calls_per_agent_per_tick", 2)),
        max_tokens=int(budget.get("max_tokens_per_call", 512)),
        db_path=run.get("db_path", "data/rooms.db"),
        max_ticks=int(run.get("max_ticks", 0)),
        base_seed=int(run.get("base_seed", 1)),
        non_instrumental_rooms=list(rooms.get("non_instrumental_rooms", ["room:tap"])),
    )
