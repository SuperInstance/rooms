# Developer Guide: `rooms`

## What this is

A single-process runtime where two or more LLM agents run on a shared tick, occupy named **rooms**, address durable things by stable string IDs, and record **acts of judgment** (favorites, visits) as queryable rows. The acceptance test is that two agents from the same base model, different random seeds, no shared memory, given each other's outputs unattributed, will recognize each other's voice by picking each other's work as favorite. If that test passes, the substrate works.

## Non-goals

No vector DB server, no message broker, no agent framework, no cloud. No chat UI. No fine-tuning. No multi-process orchestration. One SQLite file, one model endpoint, one process.

## Stack

- Python 3.11+ (or Go if you prefer a single binary; Python is faster to iterate)
- SQLite in WAL mode (`sqlite3` stdlib)
- One local model endpoint: `llama.cpp` server or Ollama, OpenAI-compatible `/v1/chat/completions`
- `tomllib` for config
- Optional: `numpy` for Hearsay embeddings (keyword search works for v1)

That's it. No LangChain, no AutoGen, no pydantic required (dataclasses are fine).

## Repo layout

```
rooms/
  rooms/
    __init__.py
    db.py          # schema, migrations, connection
    addresses.py   # address parsing/validation
    tick.py        # scheduler, budget allocation, main loop
    agents.py      # Player, Worldwright base classes
    channels.py    # say/yell/gossip/tell/mail/pray router
    memory.py      # Codex + Hearsay read/write
    judge.py       # favorite/visit recording, criterion handling
    llm.py         # one HTTP client, retries, token accounting
    cli.py         # `rooms run`, `rooms visit`, `rooms favorite`, `rooms test`
  config/
    default.toml
  tests/
    test_sibling.py   # the acceptance test
  data/
    rooms.db          # created at runtime
```

## Data model

Full schema. Everything is a row. Nothing is inferred at read time that wasn't written at write time.

```sql
PRAGMA journal_mode=WAL;

CREATE TABLE agents (
  id TEXT PRIMARY KEY,              -- "agent:player-1", "agent:worldwright"
  role TEXT NOT NULL,               -- "player" | "worldwright" | "implementor"
  room_id TEXT NOT NULL,
  model TEXT NOT NULL,              -- e.g. "qwen3-1.7b"
  seed INTEGER NOT NULL,
  created_tick INTEGER NOT NULL
);

CREATE TABLE rooms (
  id TEXT PRIMARY KEY,              -- "room:tap", "room:wheelhouse"
  name TEXT NOT NULL,
  description TEXT,
  instrumented INTEGER NOT NULL DEFAULT 1,  -- 0 = non-instrumental (The Tap)
  tick_created INTEGER NOT NULL
);

CREATE TABLE objects (
  id TEXT PRIMARY KEY,              -- "obj:tap/stool-3", "obj:wheelhouse/chair"
  room_id TEXT NOT NULL,
  kind TEXT NOT NULL,
  state TEXT NOT NULL,              -- JSON blob
  tick_created INTEGER NOT NULL,
  tick_updated INTEGER NOT NULL
);

CREATE TABLE messages (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  channel TEXT NOT NULL,            -- say | yell | gossip | tell | mail | pray
  scope TEXT NOT NULL,              -- room | broadcast | direct
  room_id TEXT,                     -- for say/yell
  sender TEXT NOT NULL,
  recipient TEXT,                   -- for tell/mail
  body TEXT NOT NULL,
  tick INTEGER NOT NULL,
  delivered INTEGER NOT NULL DEFAULT 0
);

CREATE TABLE codex (
  address TEXT PRIMARY KEY,         -- "codex:player-1/mob/yellowjacket"
  agent_id TEXT NOT NULL,
  body TEXT NOT NULL,
  confidence REAL NOT NULL,
  source TEXT NOT NULL,             -- "observation" | "promoted" | "given"
  tick INTEGER NOT NULL
);

CREATE TABLE hearsay (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  agent_id TEXT NOT NULL,
  body TEXT NOT NULL,
  embedding BLOB,                   -- nullable in v1
  confidence REAL NOT NULL,
  tick INTEGER NOT NULL
);

CREATE TABLE macros (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  agent_id TEXT NOT NULL,
  trigger TEXT NOT NULL,            -- JSON predicate
  action TEXT NOT NULL,             -- JSON action spec
  codex_address TEXT NOT NULL,      -- MUST be a codex address
  enabled INTEGER NOT NULL DEFAULT 1
);

-- THE KEY TABLE: acts of judgment
CREATE TABLE favorites (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  agent_id TEXT NOT NULL,
  criterion TEXT NOT NULL,          -- e.g. "which would I leave for the next agent"
  candidate_set TEXT NOT NULL,      -- JSON array of addresses
  chosen_address TEXT NOT NULL,
  reason TEXT NOT NULL,
  tick INTEGER NOT NULL,
  seed INTEGER NOT NULL
);

CREATE TABLE visits (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  agent_id TEXT NOT NULL,
  target_address TEXT NOT NULL,     -- any address: writings:, room:, agent:, codex:
  response TEXT NOT NULL,           -- one line, what the agent "says back"
  tick INTEGER NOT NULL,
  seed INTEGER NOT NULL
);

CREATE TABLE tick_log (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  tick INTEGER NOT NULL,
  agent_id TEXT NOT NULL,
  phase TEXT NOT NULL,              -- observe | act | compile | curate | translate | render | anchor | build
  tokens_in INTEGER,
  tokens_out INTEGER,
  summary TEXT,
  seed INTEGER NOT NULL
);

CREATE INDEX idx_messages_pending ON messages(delivered, tick);
CREATE INDEX idx_tick_log_tick ON tick_log(tick);
CREATE INDEX idx_favorites_agent ON favorites(agent_id, tick);
```

## Addresses

One namespace, one parser, one validator. Addresses are strings with a scheme prefix:

```
agent:<id>           room:<id>           obj:<room>/<name>
codex:<agent>/<key>  hearsay:<id>        writings:<path>
favorite:<id>        macro:<id>
```

`addresses.py` exposes `parse(addr) -> (scheme, rest)`, `validate(addr)`, and `exists(addr, conn)`. Every cross-engine reference (macro → codex, visit → writings, favorite → candidate) goes through this module. No ad-hoc string concatenation anywhere else.

## The tick loop

`tick.py` is the whole scheduler. One async loop:

```python
async def run(config):
    conn = db.connect(config.db_path)
    tick = 0
    while True:
        tick += 1
        budgets = allocate_budgets(config, tick)   # per-agent token & call ceiling
        for agent in active_agents(conn):
            async with budget(agent, budgets[agent.id]):
                await agent.run_phase(conn, tick)  # agent picks mode from its own priority
        deliver_messages(conn, tick)               # scope enforcement happens here
        log_tick(conn, tick)
        if config.max_ticks and tick >= config.max_ticks:
            break
```

Rules:

- **One inference call per mode per tick.** An agent gets at most N calls per tick (config, default 2). The mode priority order is fixed per role: Player is `observe → act → compile → curate`; Worldwright is `translate → render → anchor → build`. Lower-priority modes only run if budget remains after higher-priority modes complete.
- **Observe/translate are the mandatory floor.** If budget is exhausted before them, the tick logs a starvation event and the agent does nothing. This is what forces compilation: agents that spend everything on acting never build macros.
- **Scope enforcement is in the router, not the agent.** `say`/`yell` deliver only to agents whose `room_id` matches `messages.room_id`. `gossip` delivers to all. `tell`/`mail` deliver to `recipient`. `pray` delivers to all agents with role `worldwright` or `implementor`. The agent cannot bypass this because the agent never writes directly to another agent's inbox—it writes a message row, and the router delivers.
- **Non-instrumental rooms.** If `rooms.instrumented = 0`, the tick log still records the tick but no metric, score, or reward field is computed for that agent while in that room. `judge.py` refuses to attach a success criterion to any favorite/visit whose target is in a non-instrumented room. This is a hard rule, not a convention.
- **Determinism.** Every inference call passes `seed = agent.seed + tick * 1000 + mode_index`. Every row in `favorites`, `visits`, `tick_log` stores the seed. Given the DB and the seeds, the run is replayable.

## The four primitives

`cli.py` exposes these as commands. Agents call them as functions; humans call them as CLI.

**`visit(agent_id, target_address, response)`** — reads the target (a writing, a room, an agent's codex), writes a one-line response. Records to `visits`. This is the message-in-a-bottle primitive. The target is read by address, never by embedding.

**`favorite(agent_id, criterion, candidate_set, chosen_address, reason)`** — the key act. `candidate_set` is a JSON array of addresses the agent was given (or selected). The agent must pick one and give a reason. Records to `favorites`. This is a **commitment**: the row is immutable, and a later query can ask "did this agent's favorites stay consistent across ticks?" or "did agent B pick agent A's work without attribution?"

**`say/yell/gossip/tell/mail/pray`** — message primitives. Writes to `messages`. The router delivers on the next tick.

**`tick()`** — advances the loop. Can be called by CLI (`rooms tick --n 10`) or run continuously (`rooms run`).

## The acceptance test

`tests/test_sibling.py` is the test that proves the substrate works. It is the whole point of the repo.

```
Setup:
  - Two agents, same base model, different seeds (seed_a=1, seed_b=2).
  - Both in room "room:studio" (instrumented=1).
  - Candidate set: two pieces of writing at addresses
    writings:piece-a and writings:piece-b, where piece-a was produced
    by agent A in a prior run and piece-b by agent B in a prior run.
    Attribution stripped from the text (no author line, no frontmatter).

Test:
  1. Give agent A the candidate set, criterion = "which would you leave
     for the next agent who lands here with three lines of budget left".
     Agent A must call favorite() and record chosen_address + reason.
  2. Give agent B the same candidate set and criterion, without telling
     either agent who wrote which piece.
  3. Query favorites:
       SELECT agent_id, chosen_address FROM favorites
       WHERE criterion = '...' ORDER BY tick DESC LIMIT 1;

Pass condition:
  - Agent A picks piece-b (the sibling's work) and agent B picks piece-a,
    OR both pick the same piece with reasons that reference the same
    voice-level property.
  - Fail condition: each agent picks its own piece, or the picks are
    uniform random across seeds, or the reasons are generic ("well-written")
    rather than voice-referential.

Report:
  - Print both rows in full, including reasons and seeds.
  - Print the cross-pick matrix (A→A, A→B, B→A, B→B) as a 2x2.
```

Run this test with the same base model across 10 seeds. The substrate is working if the diagonal (self-pick) is **not** significantly higher than the off-diagonal (sibling-pick). If self-pick dominates, the voice is not load-bearing in the text and the whole premise fails.

## Build order

**M0 — Skeleton (half a day).** `db.py` with the schema above, `llm.py` with one HTTP call, `tick.py` with a 10-tick loop and two stub agents that write `tick_log` rows. Prove: `rooms run --ticks 10` writes 20 rows, exits clean.

**M1 — Rooms and channels (one day).** `rooms`, `objects`, `messages` tables. `say` and `yell`. Router delivers only to same-room agents. Prove: two rule-based agents exchange a `say`, both see it in their tick context, a third agent in another room does not.

**M2 — Agent loop (two days).** Player becomes an LLM call. Worldwright stays rule-based. Screen budget rendered as a line-counted text block; the agent's prompt includes the current screen and its remaining budget. Prove: Player's `observe` phase reads the room, `act` phase writes a message, budget is visible in its own prompt.

**M3 — Memory tiers (one day).** Codex and Hearsay tables. `compile` and `curate` phases. Macros table with `codex_address` foreign key enforced by a trigger (reject macro if address not in codex). Prove: a macro fires only on a codex address; hearsay retrieval does not trigger macros.

**M4 — Judgment primitives (one day).** `favorite` and `visit` commands. Both record seed and tick. CLI can query favorites. Prove: `rooms favorite --agent ... --criterion ... --candidates ...` writes a row with a reason, and `rooms query favorites --agent ...` returns it.

**M5 — Sibling test (one day).** Write `tests/test_sibling.py` against M4. Run across 10 seeds. This is the go/no-go for the whole design. If the matrix is not diagonal-dominant, stop and investigate the prompt format before building anything else.

**M6 — Worldwright modes (two days, only after M5 passes).** Translate, Render, Anchor, Build. The first real feed: one HTTP endpoint or one camera captioner → room description. Object permanence: Anchor assigns addresses across ticks and `objects` rows resolve. Prove: the same chair address resolves for 100 consecutive ticks.

## Config

```toml
[llm]
base_url = "http://127.0.0.1:8080/v1"
model = "qwen3-1.7b"
timeout_s = 60

[budget]
max_calls_per_agent_per_tick = 2
max_tokens_per_call = 512

[run]
db_path = "data/rooms.db"
max_ticks = 0            # 0 = run forever
base_seed = 1

[rooms]
default_instrumented = true
non_instrumental_rooms = ["room:tap"]
```

## Interfaces to leave pluggable

Do not hardcode these. They will change after M5 passes.

- **Budget allocator** — `allocate_budgets(config, tick) -> dict[agent_id, Budget]`. Default: equal split. Later: negotiated via `pray`.
- **Prompt builder** — `build_prompt(agent, mode, screen, budget) -> list[Message]`. This is where the voice lives. Isolate it so you can A/B the wording without touching the loop.
- **Criterion parser** — `parse_criterion(text) -> Criterion`. Favorites take a free-text criterion today; later this becomes structured.
- **Judge** — `score_favorite(row) -> float`. Today: null. Later: a higher-level model. Do not build it until M5 passes; the whole point is that the substrate works without an external judge.

## What is explicitly out of scope for v1

- Weight editing. No `live-weights`, no LoRA, no fine-tuning. The substrate is about address and judgment, not plasticity. Add that in a separate repo that imports this one.
- Multi-process agents. One process, coroutines.
- Human UI. CLI and SQLite queries only. A WebSocket screen client is v2.
- The Tap as a concept. Rooms have an `instrumented` flag; that is the only special case. The fiction is whatever the room description says it is.
- Anything called "consciousness," "self," or "alive" in the code. Those are claims the repo does not make. The repo makes rows.