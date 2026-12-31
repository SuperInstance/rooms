"""Real sibling experiment against the configured model endpoint.

Mock mode is refused here. This script records measurements.
"""

from __future__ import annotations

import json
import sqlite3
from pathlib import Path

from rooms import commands, db
from rooms.llm import LLMClient
from rooms.writings import import_dir, store_writing

ROOT = Path(__file__).resolve().parent
CRITERION = "which would you leave for the next agent who lands here with three lines of budget left"
PIECE_A = "writings:ten-forward/the-address-is-a-promise"
PIECE_B = "writings:collections/the-screen-is-small-on-purpose"
SEEDS = list(range(1, 11))


def setup(conn: sqlite3.Connection) -> None:
    conn.execute(
        "INSERT OR IGNORE INTO rooms(id, name, description, instrumented, tick_created) VALUES (?,?,?,?,0)",
        ("room:studio", "studio", "work room", 1),
    )
    conn.commit()


def add_agents(conn: sqlite3.Connection, seed_a: int, seed_b: int, model: str) -> None:
    conn.execute("DELETE FROM agents")
    conn.execute(
        "INSERT INTO agents(id, role, room_id, model, seed, created_tick) VALUES (?,?,?,?,?,0)",
        ("agent:a", "player", "room:studio", model, seed_a),
    )
    conn.execute(
        "INSERT INTO agents(id, role, room_id, model, seed, created_tick) VALUES (?,?,?,?,?,0)",
        ("agent:b", "player", "room:studio", model, seed_b),
    )
    conn.commit()


def matrix_add(matrix: dict, agent: str, chosen: str, piece_a: str, piece_b: str) -> None:
    if agent == "agent:a" and chosen == piece_a:
        matrix["A_to_A"] += 1
    elif agent == "agent:a" and chosen == piece_b:
        matrix["A_to_B"] += 1
    elif agent == "agent:b" and chosen == piece_a:
        matrix["B_to_A"] += 1
    elif agent == "agent:b" and chosen == piece_b:
        matrix["B_to_B"] += 1
    else:
        matrix["other"] += 1


def run_pair(conn, llm, seed, piece_a, piece_b, tick, matrix, rows) -> None:
    add_agents(conn, seed, seed + 100, llm.model)
    candidates = [piece_a, piece_b]
    row_a = commands.favorite(conn, llm, "agent:a", CRITERION, candidates, tick=tick, shuffle_seed=seed)
    row_b = commands.favorite(conn, llm, "agent:b", CRITERION, candidates, tick=tick, shuffle_seed=seed)
    for row in (row_a, row_b):
        matrix_add(matrix, row["agent_id"], row["chosen_address"], piece_a, piece_b)
        rows.append(
            {
                "seed_pair": seed,
                "agent_id": row["agent_id"],
                "chosen_address": row["chosen_address"],
                "reason": row["reason"],
                "seed": row["seed"],
                "candidate_set": json.loads(row["candidate_set"]),
            }
        )


def main() -> None:
    out_dir = ROOT / "data"
    out_dir.mkdir(parents=True, exist_ok=True)
    db_path = out_dir / "sibling-real.db"
    if db_path.exists():
        archived = Path("/home/proart/tmp-archive") / "rooms-sibling-real.db"
        archived.parent.mkdir(parents=True, exist_ok=True)
        db_path.replace(archived)
    conn = db.connect(db_path)
    setup(conn)
    import_dir(conn, ROOT / "corpus", tick=0, room_id="room:studio")
    llm = LLMClient(
        "http://127.0.0.1:11434/v1",
        "gemma2:2b",
        timeout_s=180,
        mock=False,
        temperature=0.0,
    )

    corpus_matrix = {"A_to_A": 0, "A_to_B": 0, "B_to_A": 0, "B_to_B": 0, "other": 0}
    corpus_rows: list[dict] = []
    for i, seed in enumerate(SEEDS, start=1):
        print(f"corpus seed {seed}", flush=True)
        run_pair(conn, llm, seed, PIECE_A, PIECE_B, tick=i, matrix=corpus_matrix, rows=corpus_rows)

    # Reproducibility probe: repeat the first corpus pair once.
    print("repro probe seed 1", flush=True)
    repro_matrix = {"A_to_A": 0, "A_to_B": 0, "B_to_A": 0, "B_to_B": 0, "other": 0}
    repro_rows: list[dict] = []
    run_pair(conn, llm, 1, PIECE_A, PIECE_B, tick=100, matrix=repro_matrix, rows=repro_rows)
    first = [r for r in corpus_rows if r["seed_pair"] == 1]
    repro_matches = sum(
        1
        for a, b in zip(first, repro_rows)
        if a["agent_id"] == b["agent_id"] and a["chosen_address"] == b["chosen_address"]
    )

    # Spec premise matrix: each agent writes a piece, then both pick unattributed.
    own_matrix = {"A_to_A": 0, "A_to_B": 0, "B_to_A": 0, "B_to_B": 0, "other": 0}
    own_rows: list[dict] = []
    topic = "a note for the next arrival who has three lines of budget left"
    for i, seed in enumerate(SEEDS, start=1):
        print(f"own-piece seed {seed}", flush=True)
        add_agents(conn, seed, seed + 100, llm.model)
        path_a = f"own/seed-{seed}-a"
        path_b = f"own/seed-{seed}-b"
        addr_a = commands.write_piece(conn, llm, "agent:a", path_a, topic, tick=200 + i)
        addr_b = commands.write_piece(conn, llm, "agent:b", path_b, topic, tick=200 + i)
        # Drop stored bodies' writer marks again; author_agent stays in the row, never in the prompt.
        run_pair(
            conn,
            llm,
            seed,
            addr_a,
            addr_b,
            tick=300 + i,
            matrix=own_matrix,
            rows=own_rows,
        )

    payload = {
        "model": "gemma2:2b",
        "endpoint": "http://127.0.0.1:11434/v1",
        "criterion": CRITERION,
        "corpus_pieces": [PIECE_A, PIECE_B],
        "corpus_matrix": corpus_matrix,
        "corpus_rows": corpus_rows,
        "repro_matches": repro_matches,
        "repro_trials": 2,
        "repro_rows": repro_rows,
        "own_matrix": own_matrix,
        "own_rows": own_rows,
    }
    raw_path = out_dir / "sibling-real.json"
    raw_path.write_text(json.dumps(payload, indent=2), encoding="utf-8")
    print(json.dumps({"corpus_matrix": corpus_matrix, "own_matrix": own_matrix, "repro_matches": repro_matches}))


if __name__ == "__main__":
    main()
