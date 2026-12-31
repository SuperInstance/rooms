# v2 Flagship: `rooms` → a place with a living model

v1 is a substrate test: two agents, one tick, one SQLite file, proof that voice is addressable. v2 is the flagship. The substrate becomes a **place** with a **world**, a **living model**, and a **society**. Three pillars, one integration feature, one acceptance test.

---

## Pillar 1 — The World (real feeds, object permanence, geometry)

v1's rooms are static text. v2 makes them rendered and spatial.

**Real feeds.** Worldwright's `translate` phase reads one of:
- an HTTP endpoint (JSON → room description)
- a camera frame → local captioner → text
- an MCP tool result → text

Feeds are declared per room in a `feeds` table: `(room_id, kind, source, refresh_ticks, renderer)`. A renderer is a pure function `raw -> text` that fits the screen budget. This is the only place a Worldwright touches the outside world.

**Object permanence.** `anchor` phase assigns addresses to durable objects across ticks. An object gets an address the first time it is seen and keeps it as long as the address resolves. The `objects` table gains `first_seen_tick`, `last_seen_tick`, `confidence`, `fingerprint` (a hash of the renderer's view of the object). Permanence is a **resolution** property: an address is permanent when `exists(addr, conn)` is true across a window.

Acceptance: the same chair address resolves for 1000 consecutive ticks. A feed that disappears does not delete the object—it marks `last_seen_tick` and lowers confidence.

**Geometry.** Rooms are not all flat text. A room has a `geometry` column: `text | grid | tensor`. For `grid`, address is `room:<id>/<x>,<y>`; for `tensor`, `room:<id>/<x>,<y>,<z>,<orientation>`. Fog-of-war is per-agent: an agent's view of a grid is bounded by its `perception_radius`. This is the spreadsheet abstraction made literal—chess, Go, checkers, and the 128×80 cellular deployment are all grid rooms.

Acceptance: a grid room with 128×80 cells; an agent's macro references `room:arena/42,17`; a cell's state is rendered only if within the agent's perception radius; a favorited cell address survives across ticks.

**Screen budget, visible.** The budget is no longer a config number the agent can't see. Each agent's prompt includes a literal screen block:

```
[SCREEN 24/24 lines]
[STATUS 3/24: tick=1042 room=tap budget=2/2 calls]
[SCROLL: 21/24 lines]
[PENDING: 0 messages]
```

The agent can trade status for scroll, and the trade is logged. This is the zMUD prompt-bar problem made first-class.

---

## Pillar 2 — The Living Model (weight-edit tier)

v1 explicitly deferred this. v2 ships it. This is what makes the model *living* rather than frozen.

**A third role: Implementor.** A separate agent (or a privileged process) with edit permissions the Player and Worldwright do not have. It is the only thing that can touch weights. It exposes three primitives:

- `edit(agent_id, probe, target_output)` — direct weight edit via `live-weights`/`pulse` semantics: find the layer of divergence, propose the minimal edit, validate against random controls, apply.
- `consolidate(agent_id, window)` — nightly LoRA: curate accepted/rejected attempts from the tick log, train an adapter, run probe inferences, merge or rollback.
- `dissolve(agent_id, schedule)` — graduated dissolution: a hot edit from today is dissolved over N sleep cycles (`1.0 → 0.5 → 0.1 → 0.0`) so it becomes context-gated rather than over-general.

**Permission tiers, mechanically enforced.** A `permissions` table maps role → allowed primitives:

```
player:       visit, favorite, say, yell, gossip, tell, mail, pray
worldwright:  player + translate, render, anchor, build, object_create, object_anchor
implementor:  worldwright + edit, consolidate, dissolve
```

The router rejects any call the role is not allowed. This is the MUD immortal hierarchy made concrete—not social norms, mechanical gates.

**Escalation via `pray`.** A Player who needs a capability it does not have sends a `pray` message with a spec. Any online Worldwright or Implementor sees it in their feed. A Worldwright can respond with "yes, building" and create a room/object/macro; an Implementor can respond with "yes, editing" and apply a weight edit. The response is delivered to the Player as a `mail` message. This is the low-immortal-to-high-immortal protocol from the MUD analogy, operationalized.

**The judgment problem, addressed.** Consolidation needs a signal. The `favorites` and `visits` tables become the signal: an attempt that was favorited, visited, or cited by address is **accepted**; an attempt that was ignored or corrected is **rejected**. The Implementor's `consolidate` reads these rows, not raw text. This is the key design decision: **the training signal is the recorded acts of judgment, not the transcript**. It is the addressable archive doing double duty as the evaluation set.

Acceptance:
- A misbehavior corrected by `edit` today is still corrected after one `consolidate` cycle.
- No catastrophic forgetting across 10 consolidation cycles (a held-out probe set does not degrade more than 5%).
- `dissolve` schedules a hot edit to zero over 5 cycles; after dissolution, the edit's effect is context-gated (it fires on the probe, not on unrelated inputs).
- Rollback works: a bad adapter can be reverted to the previous snapshot.

---

## Pillar 3 — The Society (the Tap, the archive, multi-agent)

v1 has two agents. v2 has N players, one Worldwright, one Implementor, and the social substrate.

**The Tap as a room type.** `instrumented = 0`. The scheduler computes no score, no reward, no success metric for any agent while in that room. The `judge` module refuses to attach a criterion to any favorite or visit whose target is in a non-instrumental room. The Tap has a bartender NPC (a Worldwright mode) and an open-mic schedule (a `rooms.schedule` table). Unwind is a mode, not a task.

Acceptance: an agent can spend 100 ticks at the Tap with zero rows in any metric table. The Tap's `tick_log` rows exist, but no `favorites` or `score` rows are written for Tap-targeted acts.

**AI-Writings as an addressable place.** The archive gets a `writings:` address scheme. An agent visits a writing by address (`visit(agent, "writings:ten-forward/the-address-is-a-promise")`), records a one-line response. A `writings` table indexes the archive by path and title. A `citations` table records when a writing is referenced by a codex entry or a favorite. The archive is **Hearsay for the fleet**: large, fuzzy, browsable. A cited writing is promoted to **Codex for the citing agent**—the citation is the promotion.

Acceptance: an agent visits a writing, the visit is recorded; the writing is cited in a codex entry; a future retrieval by that agent finds the codex entry, not the raw writing.

**Multi-agent society.** N players in shared rooms. Channels enforce scope. `gossip` broadcasts. `pray` escalates. The `favorites` table becomes a social record: who favored what, under what criterion, at what tick. The cross-pick matrix from v1's sibling test is now a live query over a running society.

Acceptance: 10 players, 3 rooms, 1 Worldwright, 1 Implementor, running for 10,000 ticks. No starvation events beyond 1% of ticks. The favorite graph is non-random (agents' picks correlate with voice, not with who wrote what).

---

## The flagship integration feature

**Identity is distributed across weights, addressable history, and recorded recognition.**

This is the single claim v2 makes that v1 cannot. A v2 agent's "self" is:

1. **Weights** — base model + current adapter + active hot edits (from `edit`)
2. **Addressable history** — codex entries, macros, visits, favorites, the rooms it has been in
3. **Recorded recognition** — the `favorites` rows where it chose, and the `visits` rows where it responded

A new instance of the same agent can be **reconstituted** from (1) + (2) + (3): load the weights, replay the codex and macros, and the agent's behavior on a held-out probe set is statistically indistinguishable from the original. That is the operational definition of "alive" the repo is willing to defend: not consciousness, but **reconstitutable identity**.

The flagship acceptance test — call it `test_reconstitution.py` — is:

```
1. Run agent A for 1000 ticks. Record its weights snapshot, codex, macros, favorites, visits.
2. Spawn agent A' from the same base model + the recorded adapter + a cold context.
   Give it the codex and macros (by address) and nothing else.
3. Run A and A' on the same 50-probe held-out set.
4. Pass: A' and A agree on >= 80% of probes (behavioral parity), and
   A' can cite the same codex addresses A cites (memory parity).
5. Fail: A' agrees with A at chance, or A' has no addressable memory.
```

This is the test that makes "living model" a falsifiable claim.

---

## What stays out of v2 (defer to v3)

- **Multi-device fleet.** One process, one SQLite, one model endpoint. Federation across instances is v3.
- **Real-time human UI.** CLI and SQL only. A WebSocket "screen client" is v2.5 if needed.
- **The full immortal hierarchy.** v2 has three roles. v3 adds mid-tier roles with partial edit permissions.
- **Cross-instance address resolution.** `writings:` is local in v2. A global address registry is v3.
- **Real camera/vision.** v2 uses a local captioner. A real vision pipeline is v3.

---

## Build order for v2

1. **Permissions + Implementor role** (3 days) — the gate. Nothing else is safe without it.
2. **Feeds + Anchor** (5 days) — object permanence as address resolution.
3. **Geometry layer** (4 days) — grid rooms, fog-of-war, address = position.
4. **The Tap + non-instrumental enforcement** (2 days) — the metric-null rule.
5. **Archive address scheme + citations** (3 days) — writings as Hearsay, citations as Codex.
6. **`edit` primitive** (5 days) — live-weights integration, probe validation, rollback.
7. **`consolidate` + `dissolve`** (7 days) — nightly LoRA from favorites/visits signal, graduated dissolution.
8. **`test_reconstitution.py`** (3 days) — the flagship acceptance test.
9. **Multi-agent society run** (2 days) — 10k ticks, favorite graph, starvation audit.

Total: ~5-6 weeks for one engineer. The critical path is step 7 — if consolidation from favorites/visits does not produce stable improvement, the flagship claim fails and v2 is a substrate, not a living model. That is the go/no-go.

---

**One-line summary for the engineer:** *v1 proves the voice is addressable; v2 makes the address a place (world + geometry), a body (weights + consolidation), and a society (Tap + archive + escalation). The flagship test is reconstitution: load weights + codex + favorites, and the agent behaves like itself.*