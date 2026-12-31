# rooms

A single-process Python runtime. Two or more model-backed players share a tick, sit in named rooms, and address durable things by stable string IDs. Favorites and visits are rows in SQLite.

The acceptance check is a favorite row you can `SELECT`: two players, same model, different seeds, no shared memory, each shown the same unattributed writings, each asked which piece to leave for the next arrival.

## What you need

- Python 3.11 or newer
- SQLite (stdlib)
- For a live run: an OpenAI-compatible chat endpoint. This tree defaults to `http://127.0.0.1:11434/v1` and model `gemma2:2b`.
- pytest, only to run the tests

Runtime dependencies are the Python standard library. The HTTP client uses `urllib.request`. The earlier design note named `httpx`; this tree keeps zero third-party runtime packages and records that choice here. [design]

## Layout

```
rooms/           package
config/default.toml
corpus/          imported writings
experiments/recognition.toml
tests/
data/            created at runtime
```

## Commands

From this directory:

```bash
python -m rooms init
python -m rooms agent-add --id agent:a --role player --seed 1 --room room:studio
python -m rooms agent-add --id agent:b --role player --seed 2 --room room:studio
python -m rooms import-writings --dir ./corpus
python -m rooms run --ticks 10 --stub
python -m rooms favorite --agent agent:a --criterion "leave a note" --candidates writings:piece-a,writings:piece-b --mock
python -m rooms query favorites --agent agent:a
```

`--stub` writes tick rows with no model call. `--mock` uses a deterministic stub endpoint. Mock output is an infrastructure check. It is not recognition evidence.

## Rules the code enforces

- `rooms/addresses.py` is the only address parser. Macros, visits, and favorites resolve through it. [design]
- Prompt builders do not receive an author field. Import strips bylines before a writing is stored. [design]
- A favorite or visit that targets a room with `instrumented = 0` is refused if a success criterion is attached. [design]
- A macro insert is rejected by a SQLite trigger when `codex_address` is missing from `codex`. [design]
- Each inference seed is `agent.seed + tick * 1000 + mode_index`. Favorite, visit, and tick rows store that seed. Local model seed behavior is best-effort; RESULTS.md records the measured repeat count. [design]
- `say` and `yell` deliver only inside the sender's room. `gossip` delivers to every other player. `tell` and `mail` deliver to the named recipient. `pray` delivers to worldwright or implementor roles. [design]

## Tests

```bash
TMPDIR=/home/proart/tmp python -m pytest
```

Last run: 16 passed. [measured]

## Live sibling run

`python3 run_sibling.py` calls `gemma2:2b` and writes `data/sibling-real.json`. RESULTS.md records the matrices. On the completed ten-seed run, own-piece self-picks were 10/20 and sibling-picks were 10/20. Both agents chose the second listed candidate on 20/20 own-piece rows and 20/20 corpus rows. That is a failed recognition premise, recorded as measured. The prompt was left unchanged after the count. [measured]

## Deferred

Worldwright translate, render, anchor, and build are not in this tree. The worldwright role writes rule-based tick rows only.

## Licenses

MIT and Apache-2.0. See `LICENSE-MIT` and `LICENSE-APACHE`.
