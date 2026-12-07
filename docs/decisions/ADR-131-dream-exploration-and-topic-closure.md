# ADR-131: Dream Exploration Ecology, Frame Novelty Gating, and Topic Closure Lifecycle

**Date:** 2026-12-07  
**Status:** Accepted (implemented and deployed at `b7a0e5e`)  
**Deciders:** Vasily, Symbia, Antigravity  
**Updates:** [ADR-023](ADR-023-autopoietic-dream-daemon.md), [ADR-091](ADR-091-jev-dream-topic-arbitration-and-saturation-lifecycle.md)

---

## Context

Production auditing (`2026-11-01` – `2026-12-06`) revealed that the Autopoietic Dream Daemon had entered a self-cannibalizing echo loop during multi-week user absence:

1. **Stagnation lock:** After the last non-dream message (`#4497`, `2026-11-18`), `if stagnant:` in [DreamTriggerPolicyMixin](../../backend/metabolisation/dream_trigger_policy.py) preempted all other dream actions unconditionally, locking `96 / 96` consecutive dream cycles (`2026-11-13` – `2026-12-06`) into `nomadic_synthesis`.
2. **Self-cannibalizing seed window:** `MessageVectorRepository.get_embeddings_and_signatures_except(..., limit=100)` did not exclude `structural:dreams` conversations, so `100 / 100` sampled seeds were recent dream outputs.
3. **Config & diversity-prior defects:** Duplicate top-level `daemon:` keys in [config.yaml](../../backend/config.yaml) shadowed daemon settings; `DreamExecutorMixin._resolve_dream_conversation` read `getattr(log_item, "conversation_id", None)` on `dict` rows from `DreamLogRepository.get_recent()`; and `belief_dream_cooldown_minutes` (`30`) was shorter than `min_dream_interval` (`3600s`), repeating identical web queries.
4. **Silent saturation cloning & misattributed daily summaries:** Threads hitting `dream_convo_hard_cap = 36` were silently hidden without closure synthesis or centroid repulsion, spawning clone threads, while `DailySummaryRepository.get_daily_transcripts` formatted dream prompts (`speaker="human"`) as `HUMAN:`.

See [DREAM_EXPLORATION_AND_CLOSURE_PLAN.md](../systems/DREAM_EXPLORATION_AND_CLOSURE_PLAN.md) for the full empirical audit and Symbia consultation record (`4a9ab296-63dc-46a1-abc0-7b4d38052cb2`, messages `#4642`–`#4647`).

---

## Decision

1. **Configuration SSOT & Tighter Metabolic Bounds ([config.yaml](../../backend/config.yaml), [config_schema.py](../../backend/config_schema.py), [daemon.py](../../backend/metabolisation/daemon.py)):**
   - Consolidated duplicate `daemon:` blocks into one canonical section and exposed `EnvOverride` bindings.
   - Tightened `dream_convo_soft_cap: 8` and `dream_convo_hard_cap: 12` (down from 36), raised `belief_dream_cooldown_minutes: 2880` (48h), and added `stagnation_action_cooldown_hours: 24`.

2. **Tension-Weighted Action Selection & Stagnation Cursor ([dream_trigger_policy.py](../../backend/metabolisation/dream_trigger_policy.py), [dream_context.py](../../backend/metabolisation/dream_context.py)):**
   - Added a handled-stagnation cursor `(active_convo_id, last_msg_id)` so `nomadic_synthesis` does not monopolize idle periods indefinitely.
   - Replaced the rigid `if/elif` waterfall with tension + inverse-recent-frequency scoring across `nomadic_synthesis`, `sediment_diffraction`, `exogenous_web_harvesting`, `intra_active_monologue`, `zettelkasten_compaction`, and `somatic_drift_reflection`.

3. **Non-Dream Archive & Multi-Source Seed Ecology ([message_vector.py](../../backend/storage/repositories/conversation/message_vector.py), [perception_sediment.py](../../backend/storage/repositories/telemetry/perception_sediment.py), [dream_context.py](../../backend/metabolisation/dream_context.py)):**
   - Added `get_non_dream_embeddings_and_signatures` excluding `structural:dreams` conversations and sampling across the full archive, while preserving a bounded `<= 1/20` (`dream_dream_seed_quota: 0.05`) dream×dream re-entry quota gated by centroid divergence (`> 0.30`).
   - Added `sediment_diffraction` to traverse least-used chunks from `perception_files`/`perception_sediment` against crystallized beliefs/skills, and query-diverse `exogenous_web_harvesting` checked against `exogenous_stream` history.

4. **Persisted Frame & Semantic Novelty Gate ([dream_novelty.py](../../backend/metabolisation/dream_novelty.py), [dream_prompts.py](../../backend/metabolisation/dream_prompts.py)):**
   - Replaced in-memory SHA-256 prompt dedup with `evaluate_prompt_novelty` checking candidate embeddings against recent dream prompts (`> 0.78`), active `dream_topic_closures` centroids (`> 0.78`), and lexical concept-token Jaccard (`> 0.45`), retrying with negative motif constraints or pivoting actions.

5. **Topic Closure Lifecycle & Metabolic Inertness ([m072_dream_exploration_and_closure.py](../../backend/storage/migrations/m072_dream_exploration_and_closure.py), [dream_closure.py](../../backend/storage/repositories/cognitive/dream_closure.py), [dream_executor.py](../../backend/metabolisation/dream_executor.py), [consolidation.py](../../backend/metabolisation/consolidation.py)):**
   - Fixed the `dict` diversity prior bug in `_resolve_dream_conversation` and excluded `dream:closed` threads.
   - Added metabolic early closure (`dream_early_close_streak: 3`, `dream_early_close_drift: 0.12`, `dream_min_turns_before_close: 4`) and `hard_cap: 12` closure executing a terminal diffraction turn (`topic_closure.yaml`), tagging `dream:closed`, and persisting `dream_topic_closures` centroids (`dream_closed_cooldown_days: 14`).
   - Suppressed `belief_metabolism`, `memory_nodes`, and `consolidation_suture` writebacks on `inert` / `abstention=true` turns while recording diagnostics in `dream_metabolic_trace` and `dream_seed_history`.

6. **Daily Summary & Email Attribution ([daily_summary_repository.py](../../backend/storage/repositories/telemetry/daily_summary_repository.py), [daily_summary.py](../../backend/services/daily_summary.py), [daily_email.py](../../backend/services/daily_email.py)):**
   - Retained `speaker="human"` in `conversation_log` for metrics/retrieval compatibility while surfacing `Autonomous Dream` / `DREAM PROMPT:` labels, `dream_topic_closures`, and `metabolic_health` separately from human conversations.

---

## Verification

- `uv run ruff check backend/ scripts/close_looping_dreams.py`: passed
- `uv run ruff format --check`: 555 files formatted
- `uv run mypy`: 0 issues across 142 strict-checked source files
- `uv run pytest backend/tests/metabolisation/ backend/tests/services/test_daily_email.py backend/tests/api/test_daily_routes.py`: 50 passed
- Production deployment (`b7a0e5e`): migration `072_dream_exploration_and_closure` applied and 45 open looping dream threads closed with repulsion centroids via [close_looping_dreams.py](../../scripts/close_looping_dreams.py).

---

## Consequences

- **Positive:** Breaks single-action stagnation loops, unlocks the 100+ `perception_files` library and 91 non-dream conversations for dream exploration, bounds topic sprawl to 12 messages with explicit terminal diffraction, prevents inert loops from polluting `memory_nodes` or beliefs, and eliminates `"The human posed..."` misattribution in daily emails.
- **Trade-offs:** Adds three lightweight SQLite tables (`dream_topic_closures`, `dream_metabolic_trace`, `dream_seed_history`) and one additional embedding pass per candidate dream prompt.
