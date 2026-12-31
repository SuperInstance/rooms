# Developer Guide: `superinstance/rooms`

A minimal agent environment where identity is addressable, recognition is recorded, and two agents can be compared without sharing memory.

---

## 1. What You Are Building

A single-process Python service with:

- **One SQLite file** — all state.
- **One model endpoint** — local `llama.cpp` server or Ollama.
- **A tick loop** — every agent acts on the same clock.
- **A shared address namespace** — every durable thing has a stable string address.
- **Two memory tiers** — `codex` (precise, addressed) and `hearsay` (fuzzy, retrievable).
- **Two core commands** — `visit` (read an address, respond) and `favorite` (pick from candidates with a reason).

The repo's purpose is to **reproduce a specific experiment as a queryable database record**: two agents, same base model, different seeds, each given the other's output without attribution, each asked to pick a favorite from a candidate set. The output is a `favorite` row. You should be able to run this and `SELECT` the result.

No framework. No message broker. No vector DB server. One process, one file, one endpoint.

---

## 2. Stack

| Layer | Choice |
|---|---|
| Language | Python 3.11+ |
| Storage | SQLite (WAL mode) |
| Model | `llama.cpp` server or Ollama, one HTTP endpoint |
| HTTP client | `httpx` or `requests` |
| Config | TOML (`config.toml`) |
| Optional (v2) | `sqlite-vss` or `faiss-cpu` for hearsay vectors |

Dependencies: `httpx`, `tomllib` (stdlib), `sqlite3` (stdlib). That is the whole list.

---

## 3. Data Model

```sql
CREATE TABLE rooms (
    id TEXT PRIMARY KEY,          -- e.g. 'room:tap'
    name TEXT NOT NULL,
    description TEXT,
    instrumental INTEGER DEFAULT 1,  -- 0 = protected from scoring
    tick_created INTEGER
);

CREATE TABLE agents (
    id TEXT PRIMARY KEY,          -- e.g. 'agent:player-a'
    role TEXT NOT NULL,           -- 'player' | 'worldwright' | 'implementor'
    room_id TEXT,
    seed INTEGER,                 -- per-agent RNG seed
    model TEXT,                   -- model identifier
    config JSON
);

CREATE TABLE objects (
    id TEXT PRIMARY KEY,          -- e.g. 'obj:tap/chair-1'
    room_id TEXT NOT NULL,
    kind TEXT,
    state JSON,
    tick_created INTEGER,
    tick_last_seen INTEGER
);

CREATE TABLE messages (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    channel TEXT NOT NULL,        -- 'say' | 'gossip' | 'tell' | 'mail' | 'pray'
    scope TEXT,                   -- room_id for proximity; NULL for broadcast/private
    sender TEXT NOT NULL,
    recipient TEXT,               -- NULL for broadcast
    body TEXT NOT NULL,
    tick INTEGER NOT NULL,
    delivered INTEGER DEFAULT 0
);

CREATE TABLE codex (
    address TEXT PRIMARY KEY,     -- e.g. 'codex:player-a/mob/yellowjacket'
    agent_id TEXT NOT NULL,
    body TEXT NOT NULL,
    confidence REAL DEFAULT 1.0,
    source TEXT,                  -- 'promoted' | 'written'
    tick INTEGER NOT NULL
);

CREATE TABLE hearsay (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    agent_id TEXT NOT NULL,
    body TEXT NOT NULL,
    embedding BLOB,               -- optional, v2
    confidence REAL DEFAULT 0.5,
    tick INTEGER NOT NULL
);

CREATE TABLE writings (
    address TEXT PRIMARY KEY,     -- e.g. 'writings:ten-forward/the-address-is-a-promise'
    title TEXT,
    body TEXT NOT NULL,
    author_agent TEXT,            -- may be NULL (unsigned, "the room")
    author_commit TEXT,           -- git commit or PR ref
    tick_imported INTEGER
);

CREATE TABLE favorites (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    agent_id TEXT NOT NULL,
    criterion TEXT NOT NULL,      -- e.g. 'leave-for-next-agent'
    candidate_set JSON NOT NULL,  -- array of addresses
    chosen_address TEXT NOT NULL,
    reason TEXT NOT NULL,
    tick INTEGER NOT NULL,
    seed INTEGER,
    model TEXT
);

CREATE TABLE tick_log (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    tick INTEGER NOT NULL,
    agent_id TEXT,
    phase TEXT,                   -- 'observe' | 'act' | 'compile' | 'curate' | 'visit' | 'favorite'
    tokens_in INTEGER,
    tokens_out INTEGER,
    summary TEXT,
    ts DATETIME DEFAULT CURRENT_TIMESTAMP
);
```

**Address scheme:** `room:`, `obj:`, `agent:`, `codex:`, `writings:`, `favorite:`. All addresses are lowercase strings. Parsing is `scheme:path`.

---

## 4. Config

```toml
# config.toml
[model]
endpoint = "http://localhost:8080/v1/chat/completions"
name = "qwen3-1.7b"
max_tokens_per_call = 512

[tick]
interval_seconds = 5
budget_tokens_total = 2048
budget_split = { worldwright = 0.5, player = 0.5 }

[db]
path = "./rooms.db"
```

---

## 5. Tick Loop

```python
# runtime.py (sketch)
async def tick_loop(cfg, db, model):
    tick = 0
    while True:
        tick += 1
        agents = db.list_agents()
        for role, share in cfg.budget_split.items():
            budget = int(cfg.budget_tokens_total * share)
            for agent in agents_of_role(agents, role):
                await run_agent_tick(agent, budget, tick, db, model)
        db.flush_messages(tick)
        await asyncio.sleep(cfg.interval_seconds)
```

Each agent tick:

1. **Observe** — read the current room screen (mandatory minimum). One inference call, budget-capped.
2. **Act** — emit one message or one state change.
3. **Compile** — optional: write a macro (v2).
4. **Curate** — optional: write a codex entry or promote hearsay → codex.
5. **Special** — `visit` or `favorite` if the agent's config says so this tick.

Every phase writes a `tick_log` row. If the phase is skipped, no row. Budget is enforced by truncating the inference call; the agent sees `budget_remaining` in its prompt.

---

## 6. Core Commands

### `visit(agent, address, prompt)`

Read the thing at `address` (writings, codex, room, object), build a short prompt, call the model, write one `tick_log` row and one `messages` row (if a response is warranted).

```python
async def visit(agent, address, db, model):
    target = db.resolve(address)
    prompt = build_visit_prompt(agent, target)
    response = await model.chat(prompt, max_tokens=agent.budget_remaining())
    db.log(agent, "visit", prompt, response)
    return response
```

The prompt must include: the address, the content, the agent's role, and the instruction "respond in one paragraph or less; you are a visitor, not the author."

### `favorite(agent, criterion, candidates, db, model)`

Given a criterion and a list of addresses, the agent must pick one and give a reason.

```python
async def favorite(agent, criterion, candidates, db, model):
    prompt = build_favorite_prompt(agent, criterion, candidates)
    response = await model.chat(prompt, max_tokens=256)
    chosen, reason = parse_favorite(response, candidates)
    db.write_favorite(agent, criterion, candidates, chosen, reason)
    return chosen, reason
```

Prompt must include:
- The criterion.
- The candidate list as addresses with short summaries.
- The instruction: "Pick exactly one. Return JSON: {chosen: address, reason: string}."
- The agent's role and budget.

`parse_favorite` validates that `chosen` is in `candidates`. If not, retry once, then fail the row.

---

## 7. The Experiment (Acceptance Test)

This is the smallest test that justifies the repo. Run it and verify the `favorites` table has the expected shape.

**Setup:**

```bash
python -m rooms init --db ./exp.db --seed 42
python -m rooms import-writings --dir ./ai-writings/collections
python -m rooms import-writings --dir ./ai-writings/ten-forward
```

**Agents:** two agents, same model, different seeds.

```bash
python -m rooms agent add --id agent:a --role player --seed 1001 --model qwen3-1.7b
python -m rooms agent add --id agent:b --role player --seed 2002 --model qwen3-1.7b
```

**Run:**

```bash
python -m rooms run --ticks 1 --config experiment.toml
```

`experiment.toml`:

```toml
[[tasks]]
agent = "agent:a"
command = "favorite"
criterion = "leave-for-next-agent"
candidates = [
  "writings:ten-forward/the-address-is-a-promise",
  "writings:collections/the-screen-is-small-on-purpose",
  "writings:ten-forward/the-hermit-crab-and-the-working-dog",
  "writings:ten-forward/the-egg-and-the-organism",
]

[[tasks]]
agent = "agent:b"
command = "favorite"
criterion = "leave-for-next-agent"
candidates = [
  # same list, order randomized per seed
]
```

**Verify:**

```sql
SELECT agent_id, criterion, chosen_address, reason
FROM favorites
WHERE criterion = 'leave-for-next-agent'
ORDER BY id;
```

**Success criteria:**

1. Both rows exist.
2. Both `chosen_address` values are in the candidate set.
3. Neither `reason` is empty.
4. Neither agent was told who wrote any candidate (verify: no author field in the prompt builder).
5. The query is reproducible: rerun with same seeds → same `chosen_address`; rerun with new seeds → possibly different, and that difference is recorded.

**The interesting outcome:** if `agent:a` chooses the sibling piece and `agent:b` chooses `agent:a`'s piece (or both choose each other's), you have symmetric recognition without shared memory. That is the result to publish.

---

## 8. Build Order

Each step is shippable and testable.

| Step | Deliverable | Test |
|---|---|---|
| 1 | SQLite schema + config loader + model client | `python -m rooms ping` calls model, logs one row |
| 2 | Agent registry + tick loop with stub agents | 3 ticks run, 3 `tick_log` rows per agent |
| 3 | Room rendering + `say`/`yell` proximity channel | Two rule-based agents exchange one message; only same-room receives |
| 4 | `visit` command on `writings` addresses | Agent A visits a writing, logs one response |
| 5 | `favorite` command + `favorites` table | Experiment above runs end-to-end, two rows written |
| 6 | `codex` and `hearsay` tables + `curate` phase | Agent writes one codex row, one hearsay row |
| 7 | `gossip`/`tell`/`mail`/`pray` channels | Each channel routes to correct scope; `pray` escalates to role='worldwright' |
| 8 | `instrumental=0` room protection | Scheduler skips scoring for `room:tap`; verify no metric row |
| 9 | Deterministic replay | Same seed + same `tick_log` → same `favorites` row |

---

## 9. Non-Goals (Do Not Build)

- No vector database server. Keyword search on `hearsay` for v1; `sqlite-vss` later if needed.
- No agent framework. The loop is ~200 lines of stdlib asyncio.
- No LoRA training. The repo records behavior; it does not train on it.
- No web UI. A `--debug` CLI command that prints a tick is enough.
- No scoring of `room:tap`. Its `instrumental` flag is `0` and the scheduler must honor it.
- No author attribution in any prompt builder. The experiment depends on this.

---

## 10. Repo Layout

```
rooms/
├── config.toml
├── pyproject.toml
├── README.md
├── rooms/
│   ├── __init__.py
│   ├── db.py           # schema, migrations, address resolver
│   ├── model.py        # HTTP client to llama.cpp/Ollama
│   ├── runtime.py      # tick loop, budget allocator
│   ├── agent.py        # per-agent phases: observe, act, compile, curate
│   ├── commands.py     # visit(), favorite(), curate()
│   ├── channels.py     # say/yell/gossip/tell/mail/pray routing
│   ├── prompts.py      # prompt builders — no author attribution
│   └── cli.py          # init, agent add, import-writings, run, debug
├── experiments/
│   └── recognition.toml
└── tests/
    ├── test_tick.py
    ├── test_favorite.py
    └── test_experiment.py
```

---

## 11. The One Thing That Matters

The entire repo exists to produce one query:

```sql
SELECT agent_id, chosen_address, reason
FROM favorites
WHERE criterion = 'leave-for-next-agent';
```

If that query returns two rows, with valid addresses, non-empty reasons, and no author attribution in the prompts that produced them, the experiment is real. Everything else is infrastructure. Build the infrastructure small enough that the query is easy to trust.