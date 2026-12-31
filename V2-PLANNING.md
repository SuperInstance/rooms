# ROOMS v2 — PLANNING RECORD (2026-12-31)

**Status:** design dialogue captured; v2 direction set to the *niche* frame (iteration 4).
v1 (`rooms`, iteration-2 spec) is being built by grok4 against a live Ollama endpoint.
This document records the four-iteration v2 design conversation faithfully, lands the
reframe, and gives a build order grounded in house evidence discipline. The four source
drafts are preserved verbatim in `.research-cache/rnd/rooms/design/v2/` (and ship with the repo).

**What v1 is:** a substrate test. Two agents, same base model, different seeds, no shared
memory, given each other's writings unattributed, each picks a favorite from a candidate
set; the result is a queryable `favorites` row. v1 proves *voice is addressable and
recognizable across samples*. It says nothing about development.

**What v2 must answer:** not "what components do we add" but "what would make a skeptical
observer call this a life" — a developmental *regime*, with no claim of consciousness.

---

## 1. The four-iteration dialogue (preserved)

The planning went through four drafts. Each corrected the last. The progression is the
paper trail; none is discarded.

### Iteration 1 — "a place with a living model" (three pillars)
`design/v2/01-three-pillar-living-model.md`. The substrate becomes a **place**: Pillar 1
The World (real feeds via Worldwright `translate`, object permanence as address resolution
across 1000 ticks, geometry `text|grid|tensor` with per-agent fog-of-war, visible screen
budget); Pillar 2 The Living Model (a third role **Implementor** with `edit`/`consolidate`/
`dissolve` weight primitives, mechanically-enforced permission tiers, escalation via `pray`,
training signal = recorded acts of judgment not the transcript); Pillar 3 The Society (the
Tap `instrumented=0`, AI-Writings as an addressable place with `citations` promoting Hearsay→
Codex, N-player society). Flagship claim: **identity distributed across weights + addressable
history + recorded recognition**, falsifiable by `test_reconstitution.py` (reload weights +
codex + favorites; A' agrees with A on ≥80% of 50 held-out probes). Go/no-go: consolidation
from favorites/visits must produce stable improvement or v2 is a substrate, not a living model.

### Iteration 2 — "The Consolidation Loop" (pipeline)
`design/v2/02-consolidation-loop.md`. Sharper, one claim: **taste accumulates across ticks**.
The Modelwright reads the day's `favorites`/`visits`, trains an adapter, evaluates on held-out
probes (sampled from a *different* prompt family than training, else you measure memorization),
promotes or rolls back. Components: versioned/parented/reversible adapters, consolidation
scheduler, probe set, drift monitor, **sibling regression gate** (re-run the v1 sibling test
after every promotion; fail → rollback). Schema: `adapters`, `probes`, `consolidation_runs`.
Developmental test: consistency + specificity both increase AND sibling test passes at every
promotion. The load-bearing measure is **non-collapse**: a model that learns "pick my own work"
scores well on consistency but fails the sibling test — that failure means the loop is training
self-recognition instead of voice-recognition. Hard rails: no consolidation from the Tap;
every adapter reversible; probes held out (trigger-enforced); sibling gate automatic rollback;
no promotion without an `eval_before` baseline.

### Iteration 3 — "Soft Saddle" (the regime reframe)
`design/v2/03-soft-saddle-regime.md`. Diagnosis: **neither draft treats v2 as a regime.**
Iteration 1 was a feature list (a task-completion artifact answering "what could we build",
not "what would make someone say the thing is alive"). Iteration 2 was a pipeline (cleaner,
but narrowed everything to weights — no rooms, feeds, Tap, archive, ritual; "a pipeline is
what you build when you already know what development is"). The reframe: v2 is a *property
the whole loop has*, not a component. Six directions laid out as bets, not answers:
A The Atelier (inspectability/hand-adjustability — "you cannot grow a model you cannot see"),
B The Niche (environment that reliably grows the model), C The Two-Timescale Loop (fast daytime
compilation + slow nighttime consolidation on a shared visible tick budget), D The Compilation
Ladder (deliberation→macro→reflex→weight-edit with promotion/demotion), E The Society of
Addresses (cross-agent citation graph), F The Ritual Calendar (the tick as liturgy — open mic,
consolidation sleep, morning debrief, Tap hours; "unwind is structurally necessary"). The
actual flagship named: a **longitudinal developmental run** (10,000+ ticks) whose artifact is
the **run report** — a legible, inspectable, reproducible developmental history. "The repo is
the instrument. The run is the flagship." Minimum viable regime: A+B (Atelier to see, Niche
to grow in), C couples them, F keeps the Tap from being optimized away.

### Iteration 4 — "The Voice Is in the Niche" (the unit reframe — AUTHORITATIVE)
`design/v2/04-voice-in-the-niche.md`. The sharpest turn. Both prior drafts share a hidden
assumption: **the unit of development is the agent.** Both then must invent a regression gate
to stop self-preference collapse. **That gate is a tell**: you only need a guardrail against
self-preference if you are training the agent on *its own* recognition. The need for the
guardrail is evidence the frame is wrong.

Stated carefully, the sibling experiment showed: *two samples from the same base model, given
the same context family, produced texts a third sample recognized as the same voice — without
shared memory.* The voice was not stored in either agent. It was a property of the **sample
distribution given the context family**. The agent is a seed; the context family is the thing
that grows.

---

## 2. The reframe (v2 direction of record)

**The unit is the niche, not the agent.**

- **Agent** = a sampled instance. Dies at the end of the tick. No memory. A seed.
- **Niche** = the addressable context: room + prompt family + archive shelf + codex +
  favorites history + present agents. Persists. A place.
- **Voice** = the recognizable disposition that emerges when a seed is planted in a niche.
  A property of the *niche*, not the seed. Real enough to be recognized from outside (that is
  what the experiment showed), not stored anywhere in particular.
- **Lineage** = the record of which niches were planted with which seeds, which voices were
  recognized, which adapters sedimented from which niches, which voices bequeathed to which
  archives.

The living thing is the **niche-lineage**. An agent that "develops" is a niche visited enough
times that its voice stabilized. Consolidation is **sedimentation, not accumulation**: the
individual does not get better; the voice gets *deposited* into a portable, citable object.

This dissolves self-preference at the root: the training signal is **recognition events in a
shared niche**, not "my own favorites." The sibling test is no longer a bolted-on guardrail;
it is the *definition of what the loop measures* — whether a voice is recognizable across seeds.

Four widenings fall out:
1. **Voice as a new data type** — not a dense embedding (what a text is about) but a sparse,
   criteria-based address (who this sounds like, under what criterion, with what exemplars).
   Interpretable, citable: `voice:ten-forward/bottle` is a thing you can point at, cite,
   bequeath, fork. A named, addressable, recognizable style-of-judgment.
2. **Lineage as the artifact** — not the weights but the tree of niches visited, voices
   recognized, adapters sedimented, writings bequeathed. Forkable, mergeable. **Voice breeding**
   (take voice A's adapter + voice B's favorites history, breed in a new niche) has no analogue
   in current practice.
3. **Cross-model voice** (the research frontier) — is voice recognized across *different* base
   models? If yes, voice is model-independent and the adapter is a *local sediment* of a
   portable voice. Consolidation into a model-specific adapter is then a *narrowing*, not an
   enrichment. The voice address is the portable thing.
4. **The Tap as exchange, not gym** — the non-instrumental room is where voices are *traded*.
   The metric-null rule prevents the exchange becoming a market with prices. Voice is a gift
   (the archive calls its pieces "gifts to the carver"); a gift economy needs a room where
   nothing is scored. Regulars are agents *seen* often enough to be known, not trained.

**"Alive", operationally (social definition, no consciousness claim):** an agent is alive when
its voice is recognizable across seeds, citable by address, and traceable through a lineage —
recognized by others, has recognized others, has a lineage, and can be **reconstituted by
replanting the seed in the same niche** (same room, prompt family, shelf, codex, favorites
history) and having a third sample recognize the voice. This is the only definition the sibling
experiment actually supports.

---

## 3. The v2 architecture (layers, reordered)

| Layer | What it is | Why first |
|---|---|---|
| **Addresses** | shared namespace `voice:` `niche:` `writing:` `favorite:` `lineage:` | everything references these |
| **Niches** | addressable context families (room + prompt family + shelf + codex + present agents) | the unit of development |
| **Recognition** | `favorite`/`visit` acts with criterion + reason + seed + niche_id; immutable | training signal and social record are the same table |
| **Lineages** | parent pointers on adapters, citations, niches | the artifact; forkable/breedable |
| **Sedimentation** | consolidation gated on **recognition density**, not a nightly cron | a consequence of recognition, not the engine |
| **Cross-model recognition** | is voice recognized across base models? | the test of portability vs locality |

The flagship is the **niche architecture**: a place where voices emerge, are recognized, are
cited, and can be sedimented, bequeathed, and bred. Consolidation is one operation — sedimenting
a stabilized voice into a portable adapter or codex entry — triggered when recognition density
crosses a threshold, not on a schedule.

---

## 4. Build order (N0–N6, from iteration 4)

- **N0 — Address registry.** `voice:` `niche:` `writing:` `favorite:` `lineage:` in one
  namespace; parse/validate/exists. (v1 already has `addresses.py`; extend the scheme set.)
  Acceptance: every cross-reference resolves through the one parser; no ad-hoc concat.
- **N1 — Niche as a first-class row.** `(niche_id, room_id, prompt_family, shelf_addresses,
  codex_addresses, seed, created_tick)`. Planting a seed is a query: assemble context, sample.
  Acceptance: two samples from the same niche, different seeds, produce texts a third sample
  recognizes as the same voice. [measured, two-number: recognitions / trials]
- **N2 — Recognition as a typed act.** `favorite(criterion, candidate_set, chosen_address,
  reason, seed, niche_id)`; `visit(target_address, response, seed, niche_id)`. Immutable.
  The `niche_id` column is load-bearing: it lets you ask *which niches produce which voices*.
- **N3 — Lineage pointers.** `adapters.parent_id`, `codex.parent_address`, `niche.parent_niche`.
  Acceptance: a citation chain from an adapter back to the archive shelf it came from is
  queryable in one SQL call.
- **N4 — Recognition density + sedimentation trigger.** A view
  `recognition_density(voice_address) -> count of distinct seeds that chose this voice under a
  criterion, in a niche`. Sedimentation runs when density crosses a threshold. Acceptance:
  a voice recognized by 5 distinct seeds in 3 niches gets sedimented; a voice recognized by
  1 seed does not. [pre-registered threshold, never re-tuned]
- **N5 — The non-collapse test, restated.** Not "does the agent prefer its own work" (wrong
  question). The question: **does the voice remain recognizable under a criterion it has never
  been trained on?** Novel criterion + fresh candidate set + a third sample to judge. If
  recognizable under novel criteria, it is a voice; if only under familiar criteria, it is a
  memorized preference. Load-bearing, and broader than the sibling test (needs only the niche).
- **N6 — Cross-model recognition experiment.** Take a voice recognized in model A's niche;
  plant the seed in model B; ask B to produce under the same niche; ask a third sample to
  recognize. If recognition holds, voice is model-independent. The research result the whole
  architecture is built to produce. [unverified until run; negative is a deliverable]

**Start with N0+N1, not consolidation.** If the niche is not a first-class, addressable,
queryable thing, "voice" collapses back into "style" and the architecture collapses back into
the two earlier drafts (training the agent on its own favorites with a guardrail bolted on).

---

## 5. Guards (hard rules, restated honestly)

- **The Tap is not recorded for training, and agents know it.** Gift-economy rule. Tap
  favorites are recorded in the social graph (honest record) but *never* enter the recognition
  density that triggers sedimentation. Agents know this — it keeps them from performing for
  the Tap. (v1 already enforces `instrumented=0` in `judge.py`; v2 extends it to the density view.)
- **Recognition is not preference.** A favorite is a commitment *under a criterion*; the
  criterion is stored. An agent that picks the same piece under every criterion has a bias,
  not a recognized voice. The `criterion` column detects this.
- **Sedimentation is reversible and lineage-traceable.** Every adapter has a parent; every
  codex entry a source. Rollback is a column, not a deletion.
- **Novel-criterion testing is mandatory before promotion.** Strictly broader than the sibling
  test. A voice not recognizable under a novel criterion is a memorized pattern and must not
  be sedimented.

---

## 6. Root integration — composition with the published estate [design]

The niche architecture is not new infrastructure from scratch; it composes organs already
published and gated:

- **Addresses / identity** → `polyglot-conformance` (PCON1 canonical encoding + byte-exact
  state hash; "are these two programs running the same agent?"). A `voice:`/`niche:` address
  with a canonical state hash is exactly the addressability guarantee. Cross-model recognition
  (N6) is the cross-substrate parity question this crate was built to pose.
- **Lineage / immutable recognition** → `receipt-ledger` (hash-chained receipts) +
  `origin-receipt` (anti-confabulation lateness) + `witness-receipt` (recognition organ:
  identity+digest binding, no-seal avowal). A recognition event is a receipt; a citation chain
  is a fold over the chain. `relay-receipt` carries telephone-game provenance for bequests.
- **Sedimentation governance** → `policy-chain` (sequence governance Clear/Open/Breach) +
  `budget-meter` (hierarchical metering, over-budget refused with receipt). The recognition-
  density trigger and the Tap metric-null rule are policy chains; the tick budget is a meter.
- **Vacuity discipline** → `constraint-vacuity-lint` (D1–D5). The novel-criterion guard (N5)
  must itself be non-vacuous: a "voice" test that any text passes is disease D1/D2. The
  regression-gate-as-tell insight is the same lesson — a guardrail that only fires on the
  frame's own failure mode is circular grounding (D2).
- **Inspection (the Atelier, direction A)** → `receipt-explorer` (forensic time-travel,
  first-divergence exact index). Replay any tick, diff any adapter lineage, read any favorite's
  reason+seed — the Atelier is receipt-explorer applied to the niche-lineage.

**Evidence discipline for v2 (house law, carried forward):**
- Every claim labeled `[measured]`/`[design]`/`[inferred]`/`[unverified]`.
- Two-number law: every recognition/development rate paired with its denominator and exclusion
  fraction (e.g. "recognized R/N trials, E excluded as Tap-targeted").
- Pre-registered kills frozen before the run, never re-tuned; a failed prediction is a
  deliverable. N4's density threshold and N5's novel-criterion bar are pre-registered.
- No "consciousness"/"self"/"alive" as a code claim; "alive" is the operational social
  definition in §2, falsifiable by N5/N6.
- The Tap is never a training source; enforced in the query/view, not the caller.

---

## 7. Deferred / open questions

- **Cross-model recognition (N6)** is the research frontier, not an engineering task. Whether
  voice is portable across base models is unverified; a negative result (voice is model-local)
  is itself a publishable finding and would re-type consolidation as enrichment, not narrowing.
- **The Ritual Calendar (direction F)** and the **Compilation Ladder (D)** are layers added
  once the basic niche loop runs and inspection shows what is actually compiling/citing. The
  longitudinal 10,000-tick run report (iteration 3's flagship) is the v2 deliverable that
  exercises them.
- **Voice breeding** (lineage fork/merge) needs N3 lineage pointers first; it is the natural
  product of taking the niche seriously, with no current-practice analogue.
- **Weight-edit tier** (iteration 1's Implementor `edit`/`dissolve`) is deferred behind the
  niche frame; sedimentation into adapters is a *consequence* of recognition density, not the
  engine. Direct weight edits remain a narrow targeted-correction tool, not the general path.
- v1's live sibling verdict (grok4, against Ollama) is the empirical anchor: if self-pick
  dominates off-diagonal across 10 seeds, the premise fails and the prompt format must be
  fixed before any v2 build. That go/no-go gates everything above.

---

## 8. The sentence (of record)

*The experiment did not show that an agent can develop a voice; it showed that a voice can be
recognized across samples — which means the thing that grows is the niche, not the agent, and
the flagship is the addressable, recognizable, breedable architecture of niches in which voices
are sedimented and bequeathed.*

---

### Source drafts (verbatim, preserved)
1. `design/v2/01-three-pillar-living-model.md` — v2 Flagship: rooms → a place with a living model.
2. `design/v2/02-consolidation-loop.md` — v2 Flagship: The Consolidation Loop.
3. `design/v2/03-soft-saddle-regime.md` — v2, Take Three: Soft Saddle.
4. `design/v2/04-voice-in-the-niche.md` — The Voice Is in the Niche (authoritative reframe).

v1 spec: `SPEC-iteration1.md`, `SPEC-iteration2.md` (iteration 2 authoritative). v1 build:
grok4, live Ollama endpoint, M0–M5 + sibling-recognition harness.
