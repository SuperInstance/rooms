# v2 Flagship: The Consolidation Loop

## One sentence

V1 records acts of judgment. V2 **acts on them**—the Modelwright reads the day's `favorites` and `visits`, trains an adapter on the Player's substrate, evaluates it on held-out probes, and either promotes or rolls back—so that an agent's taste **accumulates across ticks** instead of being sampled fresh each time.

## The gap v1 leaves

V1's acceptance test proves *recognition across samples*: two seeds, same model, each picks the other's voice without shared memory. That is a statement about the **text** and the **disposition**. It says nothing about **development**. A v1 agent at tick 100 is dispositionally identical to the same agent at tick 1—it has a longer transcript, but its weights are frozen. The "living model" claim is not yet operationalized.

V2 closes that gap. The flagship is the loop that turns `favorites` rows from **records** into **training signal**, with a regression gate that prevents the agent from collapsing into self-preference.

## What gets added

| Component | Job |
|---|---|
| **Adapters** | Per-agent, versioned, parented, reversible. A LoRA or a direct-edit patch. |
| **Consolidation scheduler** | Runs nightly (or every N ticks). Reads rows since last run, curates a training set, trains an adapter, evaluates, promotes or rolls back. |
| **Probe set** | Held-out `(criterion, candidate_set) → expected_address` tuples. Never in training. The only honest measure of generalization. |
| **Drift monitor** | Compares the agent's current reasons against its own prior reasons. Flags when the voice is drifting in a direction nobody asked for. |
| **Sibling regression gate** | Runs the v1 sibling test after every promotion. If it fails, roll back. This is the guardrail against self-preference collapse. |

## Schema additions

```sql
CREATE TABLE adapters (
  id TEXT PRIMARY KEY,                -- "adapter:player-1/v3"
  agent_id TEXT NOT NULL,
  path TEXT NOT NULL,                 -- file path to LoRA or patch
  parent_id TEXT,                     -- nullable for base
  tick_created INTEGER NOT NULL,
  eval_score REAL,
  promoted INTEGER NOT NULL DEFAULT 0,
  rolled_back INTEGER NOT NULL DEFAULT 0
);

CREATE TABLE probes (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  agent_id TEXT NOT NULL,
  criterion TEXT NOT NULL,
  candidate_set TEXT NOT NULL,        -- JSON array of addresses
  expected_address TEXT NOT NULL,
  tick_created INTEGER NOT NULL
);

CREATE TABLE consolidation_runs (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  tick INTEGER NOT NULL,
  agent_id TEXT NOT NULL,
  source_rows TEXT NOT NULL,          -- JSON array of favorite/visit ids
  adapter_id TEXT NOT NULL,
  eval_before REAL,
  eval_after REAL,
  sibling_test_passed INTEGER NOT NULL,
  decision TEXT NOT NULL,             -- "promote" | "rollback" | "hold"
  notes TEXT
);
```

Probes are seeded from a **different** prompt family than the ones used to generate favorites. If you generate probes from the same distribution as the training rows, you will measure memorization, not development.

## The consolidation loop

```
consolidate(agent_id, since_tick):
  1. rows = SELECT * FROM favorites WHERE agent_id = ? AND tick > since_tick
            AND criterion NOT LIKE '%generic%'          -- drop low-signal rows
            AND target_room NOT IN non_instrumental_rooms  -- The Tap is protected
  2. training = build_pairs(rows)      -- (criterion, candidate_set) -> (chosen, reason)
  3. adapter = train_lora(base_or_parent_adapter, training)
                -- or apply direct edits via live-weights for targeted corrections
  4. eval_before = score(agent, probes, current_adapter)
     eval_after  = score(agent, probes, adapter)
  5. sibling_passed = run_sibling_test(agent, adapter)   -- the v1 test, re-run
  6. decision:
       if eval_after > eval_before AND sibling_passed:
           promote(adapter); parent_id = current; current = adapter
       else:
           rollback(adapter)
  7. INSERT consolidation_runs(...)
```

`train_lora` is the default. **Direct weight edits** (the `live-weights`/Pulse pattern from earlier in this conversation) are reserved for **targeted corrections** where a single probe is failing and a minimal edit is enough—they are not the general consolidation mechanism. Keep them as a separate, narrower tool.

## The developmental acceptance test

This is the v2 go/no-go, and it is different from v1's test.

```
Setup:
  - One agent, one seed, 100 ticks.
  - Probes held out from the start (never shown to the agent).
  - Consolidation runs at ticks 10, 30, 50, 70, 90.

Measure at tick 10 and tick 90 on the same probes:
  1. Consistency:  does the agent pick the same (or voice-consistent)
                   address at both ticks for the same criterion?
  2. Specificity:  does the reason get more voice-referential over time
                   (less "well-written", more "this is the voice that
                   leaves the bar open")?
  3. Non-collapse: does the sibling test still pass after each promotion?
                   A model that has memorized its own picks will fail this.

Pass:
  - Consistency and specificity both increase across ticks, AND
  - sibling_test_passed is true at every promotion.

Fail:
  - Consistency increases but sibling test fails → self-preference collapse.
    Roll back, inspect training set for too-narrow criterion coverage.
  - Neither increases → the favorites rows are not a useful training signal;
    the criterion or probe set is wrong.
```

The **non-collapse** measure is the load-bearing one. A model that just learns "pick my own work" will score well on consistency and fail the sibling test. That failure is the signal that the consolidation loop is training **self-recognition** instead of **voice-recognition**—which is the exact failure mode the whole architecture was designed to avoid.

## Safety rails (hard rules, not conventions)

1. **No consolidation from non-instrumental rooms.** The Tap's rows are never training signal. Enforced in the query, not in the caller.
2. **Every adapter has a parent and is reversible.** `rolled_back` is a column, not a deletion. The lineage is the audit.
3. **Probes are held out.** Never in `source_rows`. Enforced by a trigger that rejects a probe address appearing in `source_rows`.
4. **The sibling test is a regression gate.** If it fails, rollback is automatic. This is the same rule as "the Tap is protected"—some things are not allowed to be optimized away.
5. **No promotion without an `eval_before` baseline.** You cannot claim improvement without a pre-consolidation score on the same probes.

## Build order for v2

**V2-M0 — Probes (half day).** Add `probes` table, a probe generator that samples from a different prompt family than the training rows, and a `score(agent, probes, adapter)` function that returns a float. Prove: scoring is deterministic given seed and probe set.

**V2-M1 — Consolidation skeleton (one day).** `consolidate()` that reads favorites, builds a dummy training set (e.g. a list of strings), and writes a `consolidation_runs` row with `decision = "hold"`. Prove: the loop runs, the row is written, nothing is promoted.

**V2-M2 — Adapter plumbing (two days).** `adapters` table, LoRA training via a local `llama.cpp` LoRA fine-tune or a `peft` script, load/unload in the model client. Prove: an agent with a new adapter produces different favorites than the base, and the base can be restored by parent_id.

**V2-M3 — The developmental test (one day).** `tests/test_development.py` implementing the three measures above. Run across 5 seeds. This is the go/no-go for the flagship. If consistency and specificity do not both increase, do not add more components—fix the criterion prompt first.

**V2-M4 — Drift monitor (one day).** A background job that compares the reasons in `favorites` at tick N vs tick N-50 and flags when the distribution shifts without a criterion change. Prove: it fires on a deliberately shifted training set and stays quiet on a stable one.

**V2-M5 — Direct-edit tool (one day, optional).** Wire `live-weights`/Pulse as a narrow tool for single-probe corrections, gated behind a `targeted_fix` flag. Not the default path. Prove: it fixes one failing probe without changing the sibling test result.

## Explicitly still out of scope in v2

- Multi-process agents. Still one process, coroutines.
- Human UI. CLI and SQLite only.
- Worldwright-side consolidation. The Worldwright is a role; its "development" is its room-building history. Add a `world_adapters` path only if the developmental test passes for the Player first.
- The Tap as a training source. Never. The Tap is where you *don't* optimize.
- Real-time weight editing as a general mechanism. Targeted corrections only. General consolidation is nightly, batched, evaluated, and reversible.

## The one-line summary for the engineer

*V1 proves two samples can recognize the same voice. V2 proves one sample can **accumulate** a voice across ticks—and the sibling regression gate is what makes the difference between development and self-preference collapse.*