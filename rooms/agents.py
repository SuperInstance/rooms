"""Player and Worldwright roles."""

from __future__ import annotations

import sqlite3

from rooms import addresses, channels, memory
from rooms.db import inference_seed
from rooms.llm import LLMClient
from rooms.prompts import build_prompt
from rooms.screen import render_screen

PLAYER_MODES = ("observe", "act", "compile", "curate")
WORLDWRIGHT_MODES = ("translate", "render", "anchor", "build")
MODE_INDEX = {
    "observe": 0,
    "act": 1,
    "compile": 2,
    "curate": 3,
    "translate": 0,
    "render": 1,
    "anchor": 2,
    "build": 3,
    "favorite": 4,
    "visit": 5,
    "write": 6,
}


def log_phase(
    conn: sqlite3.Connection,
    tick: int,
    agent_id: str,
    phase: str,
    seed: int,
    summary: str,
    tokens_in: int = 0,
    tokens_out: int = 0,
) -> None:
    conn.execute(
        """INSERT INTO tick_log(tick, agent_id, phase, tokens_in, tokens_out, summary, seed)
           VALUES (?, ?, ?, ?, ?, ?, ?)""",
        (tick, agent_id, phase, tokens_in, tokens_out, summary, seed),
    )
    conn.commit()


class Budget:
    def __init__(self, calls: int, tokens: int) -> None:
        self.calls_remaining = calls
        self.tokens_remaining = tokens

    def as_dict(self) -> dict:
        return {
            "calls_remaining": self.calls_remaining,
            "tokens_remaining": self.tokens_remaining,
        }

    def spend(self, tokens: int) -> None:
        self.calls_remaining -= 1
        self.tokens_remaining = max(0, self.tokens_remaining - tokens)


class StubAgent:
    def __init__(self, row: sqlite3.Row) -> None:
        self.row = row

    async def run_phase(self, conn: sqlite3.Connection, tick: int, budget: Budget, llm: LLMClient | None) -> None:
        seed = inference_seed(self.row["seed"], tick, 0)
        log_phase(conn, tick, self.row["id"], "observe", seed, "stub observe")


class Worldwright:
    """Rule-based. M6 translate/render/anchor/build stay deferred."""

    def __init__(self, row: sqlite3.Row) -> None:
        self.row = row

    async def run_phase(self, conn: sqlite3.Connection, tick: int, budget: Budget, llm: LLMClient | None) -> None:
        for mode in WORLDWRIGHT_MODES:
            if budget.calls_remaining <= 0:
                break
            seed = inference_seed(self.row["seed"], tick, MODE_INDEX[mode])
            log_phase(
                conn,
                tick,
                self.row["id"],
                mode,
                seed,
                f"worldwright {mode} deferred-rule tick={tick}",
            )
            budget.spend(0)


class Player:
    def __init__(self, row: sqlite3.Row) -> None:
        self.row = row

    async def run_phase(self, conn: sqlite3.Connection, tick: int, budget: Budget, llm: LLMClient | None) -> None:
        agent = dict(self.row)
        observed = False
        for mode in PLAYER_MODES:
            if mode != "observe" and not observed:
                break
            if budget.calls_remaining <= 0:
                if not observed:
                    seed = inference_seed(self.row["seed"], tick, 0)
                    log_phase(conn, tick, self.row["id"], "observe", seed, "starvation before observe")
                break
            seed = inference_seed(self.row["seed"], tick, MODE_INDEX[mode])
            screen = render_screen(conn, self.row["id"])
            if mode == "observe":
                summary = screen
                tokens_in = tokens_out = 0
                if llm is not None:
                    prompt = build_prompt(agent, mode, screen, budget.as_dict())
                    completion = llm.chat(prompt, seed=seed, max_tokens=min(128, budget.tokens_remaining or 128))
                    summary = completion.text[:400]
                    tokens_in, tokens_out = completion.tokens_in, completion.tokens_out
                    budget.spend(tokens_out)
                else:
                    budget.spend(0)
                log_phase(conn, tick, self.row["id"], mode, seed, summary, tokens_in, tokens_out)
                observed = True
            elif mode == "act":
                body = f"present in {self.row['room_id']} at tick {tick}"
                channels.post(conn, "say", self.row["id"], body, tick)
                log_phase(conn, tick, self.row["id"], mode, seed, body)
                budget.spend(0)
            elif mode == "compile":
                key = f"tick-{tick}"
                addr = memory.write_codex(
                    conn,
                    self.row["id"],
                    key,
                    f"observed room {self.row['room_id']}",
                    tick,
                    source="observation",
                )
                log_phase(conn, tick, self.row["id"], mode, seed, addr)
                budget.spend(0)
            elif mode == "curate":
                memory.write_hearsay(
                    conn,
                    self.row["id"],
                    f"tick {tick} room {self.row['room_id']}",
                    tick,
                )
                log_phase(conn, tick, self.row["id"], mode, seed, "hearsay written")
                budget.spend(0)


def load_agent(row: sqlite3.Row, stub: bool = False):
    if stub:
        return StubAgent(row)
    if row["role"] == "worldwright":
        return Worldwright(row)
    return Player(row)
