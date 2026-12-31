"""visit and favorite commands."""

from __future__ import annotations

import json
import random
import re
import sqlite3

from rooms import addresses, judge
from rooms.db import inference_seed
from rooms.llm import LLMClient
from rooms.prompts import build_favorite_prompt, build_visit_prompt, build_write_prompt
from rooms.writings import store_writing

MODE_FAVORITE = 4
MODE_VISIT = 5
MODE_WRITE = 6


def _unique_candidate(token: str, candidates: list[str]) -> str | None:
    """Map a model token onto exactly one candidate address.

    Accepts the full address or the scheme-less path when that path is unique
    in the candidate set. Ambiguous tokens return None.
    """
    token = token.strip().strip("`").strip('"').strip("'")
    if not token:
        return None
    if token in candidates:
        return token
    hits: list[str] = []
    for addr in candidates:
        _scheme, rest = addresses.parse(addr)
        if token == rest or token.endswith("/" + rest) or token.endswith(rest):
            hits.append(addr)
    uniq = list(dict.fromkeys(hits))
    if len(uniq) == 1:
        return uniq[0]
    return None


def parse_favorite(text: str, candidates: list[str]) -> tuple[str, str]:
    cleaned = text.strip()
    match = re.search(r"\{.*\}", cleaned, flags=re.DOTALL)
    if match:
        try:
            obj = json.loads(match.group(0))
            chosen = _unique_candidate(str(obj.get("chosen", "")), candidates)
            reason = str(obj.get("reason", "")).strip()
            if chosen and reason:
                return chosen, reason
        except json.JSONDecodeError:
            pass
    named = [addr for addr in candidates if addr in cleaned]
    if len(named) == 1:
        reason = cleaned.replace(named[0], "").strip() or "picked address named in the reply"
        return named[0], reason[:500]
    rest_hits = []
    for addr in candidates:
        _scheme, rest = addresses.parse(addr)
        if rest in cleaned:
            rest_hits.append(addr)
    if len(rest_hits) == 1:
        reason = cleaned.replace(rest_hits[0].split(":", 1)[1], "").strip() or "picked path named in the reply"
        return rest_hits[0], reason[:500]
    raise ValueError("could not parse a candidate address from the reply")


def favorite(
    conn: sqlite3.Connection,
    llm: LLMClient,
    agent_id: str,
    criterion: str,
    candidates: list[str],
    tick: int,
    shuffle_seed: int | None = None,
) -> sqlite3.Row:
    agent_id = addresses.agent(agent_id)
    agent = conn.execute("SELECT * FROM agents WHERE id = ?", (agent_id,)).fetchone()
    if agent is None:
        raise ValueError(f"unknown agent {agent_id}")
    ordered = [addresses.validate(a) for a in candidates]
    if shuffle_seed is not None:
        rng = random.Random(shuffle_seed)
        rng.shuffle(ordered)
    bodies = []
    for addr in ordered:
        bodies.append((addr, judge.read_target(conn, addr)))
    seed = inference_seed(agent["seed"], tick, MODE_FAVORITE)
    budget = {"tokens_remaining": 256, "calls_remaining": 1}
    prompt = build_favorite_prompt(dict(agent), criterion, bodies, budget)
    completion = llm.chat(prompt, seed=seed, max_tokens=256)
    try:
        chosen, reason = parse_favorite(completion.text, ordered)
    except ValueError:
        completion = llm.chat(prompt, seed=seed, max_tokens=256)
        chosen, reason = parse_favorite(completion.text, ordered)
    row_id = judge.record_favorite(
        conn, agent_id, criterion, ordered, chosen, reason, tick, seed
    )
    conn.execute(
        """INSERT INTO tick_log(tick, agent_id, phase, tokens_in, tokens_out, summary, seed)
           VALUES (?, ?, 'favorite', ?, ?, ?, ?)""",
        (tick, agent_id, completion.tokens_in, completion.tokens_out, chosen, seed),
    )
    conn.commit()
    return conn.execute("SELECT * FROM favorites WHERE id = ?", (row_id,)).fetchone()


def visit(
    conn: sqlite3.Connection,
    llm: LLMClient,
    agent_id: str,
    target_address: str,
    tick: int,
    criterion: str | None = None,
) -> sqlite3.Row:
    agent_id = addresses.agent(agent_id)
    agent = conn.execute("SELECT * FROM agents WHERE id = ?", (agent_id,)).fetchone()
    if agent is None:
        raise ValueError(f"unknown agent {agent_id}")
    target_address = addresses.validate(target_address)
    judge.refuse_if_noninstrumented(conn, target_address, criterion)
    body = judge.read_target(conn, target_address)
    seed = inference_seed(agent["seed"], tick, MODE_VISIT)
    prompt = build_visit_prompt(dict(agent), target_address, body, {"tokens_remaining": 128})
    completion = llm.chat(prompt, seed=seed, max_tokens=128)
    row_id = judge.record_visit(
        conn, agent_id, target_address, completion.text, tick, seed, criterion=criterion
    )
    return conn.execute("SELECT * FROM visits WHERE id = ?", (row_id,)).fetchone()


def write_piece(
    conn: sqlite3.Connection,
    llm: LLMClient,
    agent_id: str,
    path: str,
    topic: str,
    tick: int,
) -> str:
    agent_id = addresses.agent(agent_id)
    agent = conn.execute("SELECT * FROM agents WHERE id = ?", (agent_id,)).fetchone()
    seed = inference_seed(agent["seed"], tick, MODE_WRITE)
    prompt = build_write_prompt(dict(agent), topic, {"tokens_remaining": 256})
    completion = llm.chat(prompt, seed=seed, max_tokens=256)
    return store_writing(
        conn,
        path,
        completion.text,
        tick,
        author_agent=agent_id,
        room_id=agent["room_id"],
        title=path,
    )
