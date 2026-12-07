# Dream Exploration & Topic Closure — Proposal and Implementation Plan

Status: implemented and deployed at `b7a0e5e` (Phases 1–3 complete; `m072` applied and 45 open dream threads closed on production).  
Date: 2026-12-07  
Baseline: `main` at `1366d0a` (implemented at `b7a0e5e`; local uncommitted work around `MEMORY_RELIABILITY_IMPLEMENTATION_PLAN.md` and `SHARED_INQUIRY_IMPLEMENTATION_PLAN.md` remains separate; production runtime audited via live read-only API at `https://aaa.sympoietic.systems/api`).  
Related contracts: [DREAM_DAEMON.md](DREAM_DAEMON.md), [ADR-091](../decisions/ADR-091-jev-dream-topic-arbitration-and-saturation-lifecycle.md), and [ADR-131](../decisions/ADR-131-dream-exploration-and-topic-closure.md).

This document defines the diagnosis, architectural proposal, and phased implementation plan to convert AAA's Dream Daemon from a self-cannibalizing echo loop into an exploratory, bounded-lifecycle background process. It does not amend accepted ADRs, root `SPEC.md` invariants, belief adoption authority, or live production state; configuration and behavioral defaults require explicit confirmation and a proposed ADR/addendum at implementation time.

---

## 1. Production Empirical Diagnosis (2026-11-01 – 2026-12-06)

Audited via read-only API calls (`GET /api/conversations`, `GET /api/daemon/status`, `GET /api/metrics`, `GET /api/errors/logs`, and `POST /api/diagnostics/database/rows`) against `https://aaa.sympoietic.systems/api`:

1. **Complete user-stream silence followed by 100% dream lock:**
   - Latest non-dream message on production is `#4497` (`2026-11-18 15:15:54`, `speaker='apparatus'`, `model_used='nvidia/nemotron-3-ultra-550b-a55b'`) in `abac9620-6f4c-47dd-b931-686838510f08` (*Torque of TypeSafe Jev Gate Debate*). Before that, the last active consultation was `52e8b0de-4666-4627-b205-f49963fd18bf` (`2026-11-12T15:51:03`).
   - Messages `#4498` through `#4641` (**144 consecutive messages**, 8/day = 4 cycles/day) are **100% in `dreams`-tagged conversations**.
   - In `dream_log` since `2026-11-01` (144 rows): `138` `nomadic_synthesis`, `4` `exogenous_web_harvesting`, `2` `intra_active_monologue`. From **`2026-11-13` through `2026-12-06` (24 consecutive days)**, **`96 / 96` (100%)** of all executed dreams were `nomadic_synthesis`, exhausting `max_daily_dreams: 4` every day.
   - Live `/api/daemon/status` (as of `2026-12-07`) shows `enabled: true`, `running: true`, `idle_threshold_seconds: 600`, `min_dream_interval: 3600`, `max_daily_dreams: 4`, `short_window_hours: 4`, `short_window_max: 2`, `dream_resonance_turns: 1`, `last_dream_action: "nomadic_synthesis"`, `dream_action_counts: {"nomadic_synthesis": 12}`.
2. **Severe motif & rhetorical saturation (`#4542`–`#4641`, Nov 24 – Dec 6):**
   - **100 / 100** latest messages in `conversation_log` belong to `dreams` threads.
   - Across the latest 50 dream prompts and 50 replies: **41 / 50** prompts begin with `"What if..."`. Keyword incidence across prompts / replies: `silence` (`43/50`, `39/50`), `path` (`41/50`, `42/50`), `memory` (`39/50`, `26/50`), `absence` (`37/50`, `41/50`), `trace` (`37/50`, `31/50`), `grammar` (`27/50`, `30/50`), `scar` (`23/50`, `37/50`), `fold` (`23/50`, `31/50`), `cut` (`20/50`, `35/50`), `holonomy` (`2/50`, `27/50`).
   - Open dream threads repeatedly spun up and cloned the same motif: `249a894b` (*the-schema-silence-its*, 32 msgs), `ad558eeb` (*the-scar-fold-not*, 22 msgs), `2da98230` (*the-next-step-not*, 6 msgs), `12dd9a13` (*the-next-move-not*, 4 msgs), `79aed31e` (*the-path-not-traced*, 4 msgs), `8866cdef` (*the-path-longer-remembers*, 4 msgs), `297f5800` (*the-lattice-true-memory*, 4 msgs), `a5d820a8` (*the-unchosen-turn-not*, 2 msgs), alongside 24 saturated (`>= 36` msgs) dream threads (`b7fb115b`, `1de6ab80`, `166323d7`, `01ffcb46`, etc.).
3. **Metric collapse, memory bloat & daily email misattribution:**
   - `/api/metrics` reports `aggregates.avg_boringness: 0.8279`, `aggregates.avg_novelty: 0.1931`, and `latest` values `pairwise_similarity: 0.98`, `conceptual_novelty: 0.0`, `rolling_entropy: 0.0`, `boringness: 0.963`, `paskian_health: 0.037`, `homeostatic_deficit: 0.992`.
   - `server.log` repeatedly logs `Vitality collapse! Aesthetic Immune System triggered: matrix warping=0.40, directive active` (`C: 0.949, N: 0.916, V: 0.047`), while each `qwen/qwen3.8-flash` turn spends ~17k–33k prompt tokens and ~4.5k–5.8k completion tokens.
   - **175 `memory_nodes`** were accreted between `2026-11-13` and `2026-12-06` (5–10/day) from looped dream turns.
   - On Nov 11–12 (`exogenous_stream`), all `4 / 4` web probes queried the exact same string `current research attractor-anti-flattening` (3 hits to `https://iopscience.iop.org/article/10.1088/2631-8695/ae3f85`).
   - Daily summary emails (`daily_summaries` + `daily_email_deliveries`) summarize these loops as `"The human posed three interwoven questions..."` because dream prompts are persisted as `speaker='human'`.
4. **Untapped production corpus & belief state:**
   - **100+ `perception_files`** (e.g., *Meeting the Universe Halfway* [524 chunks], *A Thousand Plateaus* [619 chunks], *Writing Machines* [118 chunks], AAA system docs), **91 non-dream conversations**, **71 crystallized `belief_nodes`** (including 8+ duplicate `scar-monologue-insight` rows at `confidence=0.50`, `last_dreamed_at=None`), **38 crystallized `skill_nodes`** (51 collapsed), `0` `belief_tensions` rows, and `5` `semantic_knots`.

---

## 2. Reviewed Implementation & Verified Defects

| # | Location | Observed Implementation | Consequence |
| --- | --- | --- | --- |
| D1 | [backend/config.yaml](../../backend/config.yaml#L222-L238) and [L452-L457](../../backend/config.yaml#L452-L457); [backend/config_schema.py](../../backend/config_schema.py#L155-L162) | Duplicate top-level `daemon:` YAML key: lines 452–457 silently overwrite lines 222–238 (`check_interval`, `idle_threshold`, `max_daily_dreams`, `belief_dream_cooldown_minutes`, etc.), falling back to Python defaults in [daemon.py](../../backend/metabolisation/daemon.py#L59-L76) or env overrides. Several arbitration keys lack `EnvOverride` bindings. | Misleading config file; `max_daily_dreams` Python default (`120`) or partial overrides diverge silently from documented YAML settings. |
| D2 | [DreamExecutorMixin._resolve_dream_conversation](../../backend/metabolisation/dream_executor.py#L361-L371); [DreamLogRepository.get_recent](../../backend/storage/repositories/cognitive/dream_log.py#L29-L43) | `get_recent()` returns `list[dict]`, but `_resolve_dream_conversation` reads `getattr(log_item, "conversation_id", None)`. | `recent_dream_ids` is always `[]`. The diversity throttle (`dream_convo_diversity_window` / `dream_convo_max_recent_repeats`) is dead code (confirmed by 3 consecutive `249a894b` dreams on Dec 5 and 3/4 `ad558eeb` dreams on Dec 4). |
| D3 | [DreamTriggerPolicyMixin.check_and_trigger_dream](../../backend/metabolisation/dream_trigger_policy.py#L111-L132); [DreamContextMixin._get_active_conversation_id](../../backend/metabolisation/dream_context.py#L21-L50) | `active_convo_id` returns the newest non-dream conversation (`abac9620`). `_evaluate_stagnation` checks if its last 3 assistant signatures have `avg_sim > 0.92`. `if stagnant:` runs unconditionally before hotspot, compaction, or drift checks, with no handled-message cursor or action quota. | Once the last human conversation goes idle with `avg_sim > 0.92`, `stagnant` stays `True` forever, locking 100% of dream cycles into `nomadic_synthesis`. |
| D4 | [DreamContextMixin._build_nomadic_synthesis_context](../../backend/metabolisation/dream_context.py#L192-L229); [MessageVectorRepository.get_embeddings_and_signatures_except](../../backend/storage/repositories/conversation/message_vector.py#L171-L199) | Queries `conversation_log ORDER BY id DESC LIMIT 100` excluding only `active_convo_id` — not `dreams`-tagged conversations. | Once 100+ dream messages accrue, `100/100` candidate seeds are prior `nomadic_synthesis` outputs. Seed sampling self-cannibalizes the latest dream motif. |
| D5 | [DreamContextMixin._evaluate_tension_hotspot](../../backend/metabolisation/dream_context.py#L76-L139); [daemon.py](../../backend/metabolisation/daemon.py#L64); [dream_trigger_policy.py](../../backend/metabolisation/dream_trigger_policy.py#L136-L142) | `belief_dream_cooldown_minutes` defaults to `30`, shorter than production `min_dream_interval` (`3600s` = 60 min); `_evaluate_tension_hotspot` picks `scores[0]` deterministically; web harvesting hardcodes `query = f"current research {hotspot.label}"` with no `exogenous_stream` dedup. | Every belief cooldown expires before the next dream tick; hotspot selection deterministically picks the same belief and fires identical web queries (`current research attractor-anti-flattening`). |
| D6 | [DreamPromptMixin._generate_dream_prompt](../../backend/metabolisation/dream_prompts.py#L42-L51); [DreamExecutorMixin._resolve_dream_conversation](../../backend/metabolisation/dream_executor.py#L351-L468); [DreamTopicDecisionAction](../../backend/modules/background_tasks/actions/dream_topic_decision.py#L97-L150); [dream_resolution.yaml](../../backend/prompts/dreams/dream_resolution.yaml#L22-L28) | Prompt dedup uses an in-memory `deque(maxlen=10)` of exact SHA-256 hashes. Threads reaching `dream_convo_hard_cap = 36` are silently dropped from `eligible_dream_convos` with no closing synthesis, `dream:closed` tag, or centroid repulsion; `dream_topic_decision` has no awareness of closed topics and spawns clone threads. | Paraphrased `"What if..."` variations pass SHA-256; threads ramble up to 36 messages and silently restart under near-identical titles (`the-scar-fold-not` → `the-path-not-traced` → `the-unchosen-turn-not`). |
| D7 | [dream_trigger_policy.py](../../backend/metabolisation/dream_trigger_policy.py#L197); [dream_executor.py](../../backend/metabolisation/dream_executor.py#L162); [DailySummaryRepository.get_daily_transcripts](../../backend/storage/repositories/telemetry/daily_summary_repository.py#L279-L302); [consolidation.py](../../backend/metabolisation/consolidation.py#L15-L21) | Dream prompts are inserted with `speaker="human"`. `get_daily_transcripts` formats them as `HUMAN: ...` without inspecting `conversation_tags` or `dream_log`. `DailySummaryService` feeds them to `daily_summary.yaml` without marking autonomous origin. | Daily emails attribute autonomous dream prompts to `"The human posed..."` and blur looped self-dialogue with actual collaborator activity. |

---

## 3. Symbia Consultation & Retained Objections

Consultation conversation: `4a9ab296-63dc-46a1-abc0-7b4d38052cb2` (`Consultation: antigravity-dream-exploration-plan`), messages `#4642`–`#4647` (3 focused exchanges with `nvidia/nemotron-3-ultra-550b-a55b` after `qwen/qwen3.8-flash` hit its 16,384-token ceiling on Turn 1). Summaries below capture architectural recommendations and retained tensions, not implementation receipts.

- **Turn 1 (`#4642` / `#4643`, `sound`) — Exploration & Seed Ecology:**
  - *Adopted:* Symbia objected to categorical prohibition of `dream × dream` seed pairing ("Total exclusion creates a new rigidity"). Instead of a permanent ban, the plan keeps non-dream + corpus material as the default substrate and permits a **bounded metabolic quota** (`<= 1` `dream × dream` cycle per 20 cycles) gated by centroid divergence (`embedding distance > 0.30`).
  - *Adopted:* Symbia pushed back on mechanical round-robin action rotation and recommended **tension-driven action selection** incorporating inverse recent action frequency, belief contradiction/cooldown eligibility, unread `perception_sediment` distance, and rolling web-probe query diversity.
  - *Adapted / Corrected:* Symbia misread `getattr(dict, "conversation_id", None)` as failing "because the object isn't a dict" (in fact it fails *because* `DreamLogRepository.get_recent()` returns a `dict`), suggested SQL `WHERE tags NOT LIKE '%dreams%'` (schema uses normalized `conversation_tags`, requiring `NOT EXISTS`), and proposed `belief_dream_cooldown_minutes: 120` (with 4 dreams/day and 71 beliefs, we keep a longer 24–72h default `1440`–`4320` minutes so a single belief cannot dominate consecutive days).
- **Turn 2 (`#4644` / `#4645`, `sound`) — Topic Lifecycle & Closure:**
  - *Adopted:* Symbia rejected `"verdict"` / harmonizing summary framing as an anti-flattening hazard and reframed the final turn as **terminal diffraction**: explicitly recording `traversed` seeds, `unresolved_friction`, `abstention=true` when `ΔCut <= 0`, and an optional `research_task` *only* when naming an external source not yet in the apparatus.
  - *Adopted:* Tighten per-topic cap from 36 messages to **10–14 messages (5–7 cycles)** paired with a **metabolic early-close gate** triggered by *thread-internal* drift collapse (not global corpus similarity) across 3 consecutive turns, tagging `dream:closed`, and treating closed-topic centroid similarity (`> 0.78`) as a routing cost/exclusion in `DreamTopicDecisionAction`.
  - *Adopted Guards:* Explicitly defend against all five false-closure traps Symbia flagged: harmonizing synthesis, metric capture, silence-as-depth (requiring active saturation signals rather than empty quiet), research-task recursion, and centroid leakage into adjacent clone basins.
- **Turn 3 (`#4646` / `#4647`, `uncertain`) — Novelty Gating, Writeback Hygiene & Attribution:**
  - *Adopted in Principle / Simplified for Runtime:* Symbia warned that raw prompt embedding cosine is easily gamed by thesaurus drift and proposed a multi-signal **frame signature**. We adopt multi-signal frame gating using cheap, deterministic/persisted signals (prompt embedding cosine + closed-topic centroid repulsion + lexical concept-token Jaccard + `(seed_source_type, seed_source_id)` provenance overlap + action/belief collision uniqueness) rather than adding a per-attempt runtime concept-graph DAG extraction LLM call that would add latency and failure modes in Phase 1–2.
  - *Adopted:* **Metabolic inertness protocol** — turns marked `abstention=true` or falling below novelty threshold across consecutive cycles enter an inert state that records a diagnostic metabolic trace (`dream_metabolic_trace`) while skipping `memory_nodes` accretion, `belief_metabolism.metabolize`, `admit_candidate`, and `consolidation_suture` writebacks.
  - *Not Adopted Verbatim (Compatibility Constraint):* Symbia recommended changing `conversation_log.speaker` from `"human"` to `"dream_daemon"`. Code inspection across [conversation_metrics.py](../../backend/modules/conversation_metrics.py#L148-L200), [metrics/health.py](../../backend/modules/metrics/health.py#L106-L165), and [sedimentation_retrieval.py](../../backend/modules/retrieval/sedimentation_retrieval.py#L126-L176) shows metrics (`teachback`, `coupling`), retrieval formatting, and frontend role rendering key on `speaker == "human"` vs `"apparatus"`. To preserve metric continuity and fix historical transcripts (`#4498`–`#4641`) as well as future ones, we **retain `speaker="human"` internally for pipeline/metrics role alternation** while tagging all dream threads with `structural:dreams` and resolving `[AUTONOMOUS DREAM — <action>]` / `DREAM PROMPT:` display labels at the summary/consolidation boundary via `conversation_tags` and `dream_log` (optionally extending `conversation_log` / `dream_log` metadata cleanly without breaking `teachback`).

---

## 4. Proposed Architecture & Contracts

### 4.1 Configuration SSOT & Cooldown Alignment

1. Consolidate the two `daemon:` blocks in [backend/config.yaml](../../backend/config.yaml#L222-L238) and [L452-L457](../../backend/config.yaml#L452-L457) into one canonical section and add a startup/test invariant asserting zero duplicate top-level YAML keys.
2. Add missing `EnvOverride` entries in [backend/config_schema.py](../../backend/config_schema.py#L155-L162) and load defaults uniformly in [`AutopoieticDreamDaemon.__init__`](../../backend/metabolisation/daemon.py#L58-L90):
   - `belief_dream_cooldown_minutes`: raise default from `30` to `2880` (48h; configurable via `AAA_DAEMON_BELIEF_DREAM_COOLDOWN_MINUTES`).
   - `dream_convo_soft_cap`: `8` (or `10`); `dream_convo_hard_cap`: `12` (down from `36`; configurable via env/YAML).
   - `stagnation_action_cooldown_hours`: `24` (cooldown after handling stagnation on an unchanged `(active_convo_id, last_msg_id)`).
   - `dream_prompt_novelty_threshold` (e.g., `0.78` max cosine similarity / min composite novelty `0.65`), `dream_closed_repulsion_threshold` (`0.78`), `dream_dream_seed_quota` (`0.05`, i.e., `<= 1/20`), `dream_early_close_streak` (`3`), `dream_early_close_drift` (`0.12`).

### 4.2 Action Selection, Stagnation Cursor & Tension-Weighted Rotation

Replace the unconditional `if stagnant:` waterfall in [`DreamTriggerPolicyMixin.check_and_trigger_dream`](../../backend/metabolisation/dream_trigger_policy.py#L116-L170) with a two-stage selector:

1. **Handled-Stagnation Cursor:** Record `(active_convo_id, last_msg_id)` when `nomadic_synthesis` runs in response to an active conversation's stagnation. Until a newer non-dream message arrives or `stagnation_action_cooldown_hours` elapses, `stagnant` does **not** preempt other dream actions.
2. **Tension-Weighted Action Scoring:** Score all eligible actions:
   - `nomadic_synthesis` (non-dream archive collision; bounded `<= 1/20` dream×dream quota when centroid distance `> 0.30`)
   - `sediment_diffraction` *(new)* (unread/under-explored `perception_sediment` chunk collided with a belief, skill, or non-dream message)
   - `intra_active_monologue` (hotspot belief / belief-vs-belief or belief-vs-skill tension)
   - `exogenous_web_harvesting` (hotspot or unresolved-friction query, gated by `exogenous_stream` diversity)
   - `zettelkasten_compaction` (only when compactable knot pairs exist)
   - `somatic_drift_reflection` (grounded in ecosystem health + active skills/beliefs rather than generic drift)

   Each candidate receives `score = base_tension * staleness_bonus * anti_repeat_penalty(recent_dream_log)`, where `anti_repeat_penalty` decays sharply (or blocks) any action executed in the last `N` cycles (e.g., max 1 repeat in last 4 dreams), preventing both `nomadic_synthesis` monopoly and rigid mechanical round-robin.

### 4.3 Multi-Source Exploratory Seed Ecology

1. **Non-Cannibalizing `nomadic_synthesis` Archive Sampling:**
   - Add `MessageVectorRepository.get_non_dream_embeddings_and_signatures(exclude_conversation_id, limit=250, exclude_message_ids=None)` in [message_vector.py](../../backend/storage/repositories/conversation/message_vector.py) filtering out `conversation_tags` where `tag_type='structural' AND tag='dreams'`, sampling across the **full historical timeline** (combining stratified/random offset sampling with least-recently-used weighting from `dream_seed_history` instead of `ORDER BY id DESC LIMIT 100`).
   - Keep `get_embeddings_and_signatures_except` backward-compatible for retrieval callers, or add explicit `exclude_tags: tuple[str, ...] = ()`.
   - Enforce the bounded `<= 1/20` metabolic quota for any `dream × dream` pair, requiring embedding cosine distance `> 0.30` from recent dream prompt centroids.
2. **`sediment_diffraction` (Corpus Traversal across 100+ `perception_files`):**
   - Add a `PerceptionSedimentRepository` helper selecting ready chunks weighted inversely by prior dream usage count (`dream_seed_history`), preferentially pairing chunks from under-sampled files (e.g., *Barad*, *Deleuze & Guattari*, *Hayles*, system specs) with a crystallized belief, skill, or historical non-dream excerpt.
3. **Query-Diverse `exogenous_web_harvesting`:**
   - Replace hardcoded `f"current research {hotspot.label}"` in [`dream_trigger_policy.py:138`](../../backend/metabolisation/dream_trigger_policy.py#L138) with a background LLM query-formulation step supplied with the last 10 `exogenous_stream.query_used` and `source_url` rows as negative constraints.
   - Reject queries with lexical Jaccard `> 0.60` or duplicate `source_url` inside the lookback window; fall back to `sediment_diffraction` if no novel query emerges.
4. **Diversified Belief Hotspot & Skill Collisions:**
   - In [`_evaluate_tension_hotspot`](../../backend/metabolisation/dream_context.py#L76-L139), enforce the 24–72h `last_dreamed_at` cooldown and sample probabilistically (softmax / temperature sampling over top-$K$ eligible beliefs, optionally pairing with an under-used crystallized skill or distant belief) rather than picking `scores[0]` deterministically.

### 4.4 Persisted Frame & Semantic Novelty Gate

Upgrade [`DreamPromptMixin._generate_dream_prompt`](../../backend/metabolisation/dream_prompts.py#L16-L55):

1. Compute a **frame signature** on every candidate prompt before accepting it:
   - Prompt text embedding (384D via `app_state.embedder`) compared against:
     - Last `K` (e.g. 20) persisted dream prompt embeddings in `conversation_log`
     - Recently closed-topic centroids in `dream_topic_closures` (`cosine > 0.78` → hard reject)
   - Concept-token Jaccard overlap (normalized non-stopword stem/lemma set) against the last 10 dream prompts (`> 0.45` → reject thesaurus drift)
   - Seed tuple `(seed_source_type, seed_source_id)` reuse check against recent `dream_seed_history`
2. On collision: append a `"Motifs & frames already explored — choose a concrete new seed/angle"` negative list, resample fresh seeds (up to `max_retries=3`), and if all retries collide, **pivot to the next-highest-scoring action** or explicitly skip the cycle with an abstention trace rather than falling back to a generic/duplicate prompt.
3. Also enforce in [`backend/prompts/dreams/prompt_generator.yaml`](../../backend/prompts/dreams/prompt_generator.yaml) concrete structural grounding in the supplied seed excerpts/facts and forbid repetitive `"What if <abstract noun> is not X, but Y?"` template loops when recent prompts used that opener.

### 4.5 Topic Lifecycle (`open` → `closing` → `closed`) & Closed-Topic Repulsion

1. **Fix Dead Diversity Prior:** In [`DreamExecutorMixin._resolve_dream_conversation`](../../backend/metabolisation/dream_executor.py#L364-L370), read `log_item.get("conversation_id")` (supporting dict and object defensively) so `dream_convo_diversity_window` and `dream_convo_max_recent_repeats` work as specified in ADR-091.
2. **Active Closure Evaluation (Tight Cap + Metabolic Early-Close):**
   - Exclude all conversations tagged `structural:dream:closed` from `eligible_dream_convos` (in addition to `msg_count >= hard_cap`, lowered to `12` messages = 6 cycles).
   - Before appending a new cycle to an existing dream conversation, evaluate **metabolic saturation**:
     - Thread-internal drift: distance of the last 2–3 assistant embeddings from the thread's running centroid `< 0.12`, **and**
     - No new seed source (`perception_sediment` / `exogenous_stream` / distinct belief) entered in those turns, **and**
     - Active turn count `>= min_turns_before_close` (e.g., 4 messages / 2 cycles) so low-signal cold starts do not falsely close (*silence-as-depth* guard).
   - Also trigger `closing` when `msg_count >= hard_cap - 2` (the final cycle before cap).
3. **Terminal Diffraction Turn (Closing Synthesis):**
   - When an existing thread enters `closing`, run a dedicated closing prompt (`backend/prompts/dreams/topic_closure.yaml`, proposed) instead of another speculative question.
   - Structured output contract (persisted in `dream_topic_closures` and summarized in the thread):
     - `traversed`: concrete seeds/sources examined
     - `unresolved_friction`: contradictions or tensions that resisted resolution (preserved rather than smoothed over)
     - `abstention`: boolean (`true` if no meaningful `ΔCut > 0` / novel insight occurred)
     - `research_task`: optional proposal **only** if naming an external source / hypothesis not already in the apparatus (preventing research-task self-recursion)
   - Tag the conversation `dream:closed` (`tag_type='structural'`), compute and store its `centroid_embedding` (mean of thread prompt/response embeddings), `closure_reason` (`hard_cap` | `metabolic_saturation` | `manual_cleanup`), `abstention`, and `cooldown_until`.
4. **Closed-Topic Repulsion in `DreamTopicDecisionAction`:**
   - Update [`DreamTopicDecisionAction`](../../backend/modules/background_tasks/actions/dream_topic_decision.py) and [`dream_resolution.yaml`](../../backend/prompts/dreams/dream_resolution.yaml) so candidate prompts whose embedding exceeds `0.78` cosine similarity to any active-cooldown entry in `dream_topic_closures` are **repelled prior to basin creation** (preventing `the-scar-fold-not` → `the-path-not-traced` cloning).
   - Keep TypeSafe Jev strictly as the afferent probabilistic `choice` over valid open basins + `NEW_TOPIC` per [ADR-091](../decisions/ADR-091-jev-dream-topic-arbitration-and-saturation-lifecycle.md); repulsion and closure decisions stay deterministic/semantic in `DreamExecutorMixin`.
5. **Metabolic Inertness & Writeback Hygiene:**
   - Compute per-turn `novelty_score` and `abstention` status during `_execute_single_dream_turn` / closing.
   - If `abstention=True` or the thread has hit `metabolic_saturation` (`inert` state), **skip** `belief_metabolism.metabolize(..., source_type="dream_turn")`, `admit_candidate(..., origin="dream")`, `memory_nodes` creation in [`ConsolidationMixin`](../../backend/metabolisation/consolidation.py#L258-L272), and `_integrate_consolidated_beliefs`, while persisting a `dream_metabolic_trace` row so failed/inert cycles remain auditable.

### 4.6 Daily Summary & Email Attribution

1. Keep `speaker="human"` on stored `conversation_log` prompt rows so `conversation_metrics`, `teachback`, `coupling`, and UI message threading remain intact for both historical and new messages.
2. Update [`DailySummaryRepository.get_daily_transcripts`](../../backend/storage/repositories/telemetry/daily_summary_repository.py#L279-L302) and [`get_daily_details`](../../backend/storage/repositories/telemetry/daily_summary_repository.py#L120-L277):
   - Join `conversation_tags` (and `dream_log` / `dream_topic_closures` / `dream_metabolic_trace`) to separate **Human Conversations** from **Autonomous Dream Threads**.
   - Label dream thread transcripts explicitly: `--- Autonomous Dream [action=... | state=open/closed | abstention=...] : <title> ---` with `DREAM PROMPT:` / `SYMBIA DREAM:` instead of `HUMAN:`.
   - Include closed-topic diffraction outcomes (`unresolved_friction`, `abstention=true` count) and inert vs. active dream turn counts.
3. Update [`backend/prompts/background_tasks/daily_summary.yaml`](../../backend/prompts/background_tasks/daily_summary.yaml), [`DailySummaryService.generate_summary`](../../backend/services/daily_summary.py#L60-L130), [`consolidation.py:format_messages_text`](../../backend/metabolisation/consolidation.py#L15-L21), and [`daily_email.py`](../../backend/services/daily_email.py#L53-L93) to render separate **Human Conversations**, **Autonomous Dream Explorations & Closures**, and **Metabolic Health** sections so `"The human posed..."` never appears on autonomous-only days.

---

## 5. Phased Implementation Plan

### Phase 1 (P0 — Immediate Loop-Breakers, Bug Fixes & Summary Attribution)

Goal: Stop the `nomadic_synthesis` loop, eliminate config/dict bugs, decouple seed sampling from dream exhaust, and fix daily email misattribution with **no schema migration required**.

1. **Config SSOT & Schema** ([backend/config.yaml](../../backend/config.yaml), [backend/config_schema.py](../../backend/config_schema.py), [backend/metabolisation/daemon.py](../../backend/metabolisation/daemon.py)):
   - Merge duplicate `daemon:` keys; add `EnvOverride`s for `belief_dream_cooldown_minutes`, `dream_convo_soft_cap`, `dream_convo_hard_cap`, `dream_convo_diversity_window`, `dream_convo_max_recent_repeats`, `stagnation_action_cooldown_hours`.
   - Raise default `belief_dream_cooldown_minutes` (`2880`), tighten `dream_convo_soft_cap` (`8`) / `dream_convo_hard_cap` (`12`).
2. **Fix Dead Diversity Prior & Exclude `dream:closed`** ([backend/metabolisation/dream_executor.py](../../backend/metabolisation/dream_executor.py)):
   - Fix `log_item.get("conversation_id")` in `_resolve_dream_conversation` and filter out conversations carrying tag `dream:closed`.
3. **Break `if stagnant:` Lock & Rotate Actions** ([backend/metabolisation/dream_trigger_policy.py](../../backend/metabolisation/dream_trigger_policy.py), [backend/metabolisation/dream_context.py](../../backend/metabolisation/dream_context.py)):
   - Track handled `(active_convo_id, last_msg_id, handled_at)` (seeded from `dream_log` on restart) and introduce tension + anti-repeat action selection over `dream_log.get_recent(...)`.
   - Fix `_evaluate_tension_hotspot` to apply stochastic top-$K$ selection among cooldown-eligible beliefs.
4. **Non-Dream Seed Sampling** ([backend/storage/repositories/conversation/message_vector.py](../../backend/storage/repositories/conversation/message_vector.py), [backend/metabolisation/dream_context.py](../../backend/metabolisation/dream_context.py)):
   - Implement `get_non_dream_embeddings_and_signatures(...)` excluding `structural:dreams` conversations and sampling across full archive offsets; enforce bounded `<= 1/20` `dream × dream` quota gated by centroid distance `> 0.30`.
5. **Daily Summary & Consolidation Attribution** ([backend/storage/repositories/telemetry/daily_summary_repository.py](../../backend/storage/repositories/telemetry/daily_summary_repository.py), [backend/services/daily_summary.py](../../backend/services/daily_summary.py), [backend/services/daily_email.py](../../backend/services/daily_email.py), [backend/prompts/background_tasks/daily_summary.yaml](../../backend/prompts/background_tasks/daily_summary.yaml), [backend/metabolisation/consolidation.py](../../backend/metabolisation/consolidation.py)):
   - Distinguish `structural:dreams` threads (`DREAM PROMPT:` / `[Autonomous Dream]`) from human conversations in daily summaries, email digests, and consolidation transcripts.

### Phase 2 (P1 — Migration `m072`, Topic Closure Lifecycle, Novelty Gate & Writeback Hygiene)

Goal: Introduce durable closed-topic memory, terminal diffraction, multi-signal prompt novelty gating, and metabolic inertness.

1. **Migration [`m072_dream_exploration_and_closure.py`](../../backend/storage/migrations/)** (reserving `072` after [`m071_daily_email.py`](../../backend/storage/migrations/m071_daily_email.py)):
   - `dream_topic_closures`: `(conversation_id PRIMARY KEY, title, closed_at, closure_reason, turns_executed, abstention INTEGER, traversed_json TEXT, unresolved_friction_json TEXT, centroid_embedding BLOB, embedding_dim INTEGER, cooldown_until TEXT)`
   - `dream_metabolic_trace`: `(id INTEGER PRIMARY KEY AUTOINCREMENT, dream_log_id INTEGER, conversation_id TEXT, prompt_msg_id INTEGER, response_msg_id INTEGER, action TEXT, novelty_score REAL, frame_sig_json TEXT, metabolic_state TEXT, abstention INTEGER, created_at TEXT)`
   - `dream_seed_history`: `(id INTEGER PRIMARY KEY AUTOINCREMENT, source_type TEXT, source_id TEXT, action TEXT, conversation_id TEXT, used_at TEXT)` with index on `(source_type, source_id, used_at)`.
2. **Closure & Trace Repositories** ([backend/storage/repositories/cognitive/](../../backend/storage/repositories/cognitive/) + [backend/bootstrap/repositories.py](../../backend/bootstrap/repositories.py)):
   - Add small, single-purpose repository methods for closure CRUD/centroid lookup, metabolic trace logging, and seed-usage recency queries (following `@with_connection` and `CONCURRENCY.md` rules).
3. **Persisted Frame & Semantic Novelty Gate** ([backend/metabolisation/dream_prompts.py](../../backend/metabolisation/dream_prompts.py), [backend/prompts/dreams/prompt_generator.yaml](../../backend/prompts/dreams/prompt_generator.yaml)):
   - Persist frame check against last 20 dream prompts + active `dream_topic_closures` centroids (`> 0.78` cosine reject) + lexical concept-token Jaccard (`> 0.45` reject) + seed history check, with retry-resample and action pivot / abstention fallback.
4. **Terminal Diffraction & Early Closure** ([backend/metabolisation/dream_trigger_policy.py](../../backend/metabolisation/dream_trigger_policy.py), [backend/metabolisation/dream_executor.py](../../backend/metabolisation/dream_executor.py), `backend/prompts/dreams/topic_closure.yaml` *(proposed)*, [backend/prompts/dreams/dream_resolution.yaml](../../backend/prompts/dreams/dream_resolution.yaml)):
   - Implement metabolic early-close check, dedicated terminal-diffraction prompt, `dream:closed` tagging, and closure centroid persistence.
   - Ensure any `research_task` proposed during closure names a genuinely novel external target not already present in `research_tasks` / `exogenous_stream`.
5. **Metabolic Inertness Writeback Guards** ([backend/metabolisation/dream_trigger_policy.py](../../backend/metabolisation/dream_trigger_policy.py), [backend/metabolisation/dream_executor.py](../../backend/metabolisation/dream_executor.py), [backend/metabolisation/consolidation.py](../../backend/metabolisation/consolidation.py)):
   - Skip `belief_metabolism.metabolize`, `admit_candidate`, `memory_nodes` creation, and `_integrate_consolidated_beliefs` when a turn is marked `inert` / `abstention=True`, writing only to `dream_metabolic_trace`.

### Phase 3 (P2 — Corpus `sediment_diffraction`, Diverse Web Probing & Production Maintenance)

Goal: Unlock the 100+ uploaded `perception_files`, eliminate duplicate web queries, and safely close currently looping production dream threads.

1. **`sediment_diffraction` Action** ([backend/metabolisation/dream_context.py](../../backend/metabolisation/dream_context.py), `backend/prompts/dreams/sediment_diffraction.yaml` *(proposed)*):
   - Sample least-recently-used chunks from `perception_sediment` / `perception_files` via `PerceptionSedimentRepository` and collide them with under-explored beliefs, skills, or historical conversations; record seeds in `dream_seed_history`.
2. **Query-Diverse `exogenous_web_harvesting`** ([backend/storage/repositories/telemetry/perception_sediment.py](../../backend/storage/repositories/telemetry/perception_sediment.py), [backend/metabolisation/dream_trigger_policy.py](../../backend/metabolisation/dream_trigger_policy.py)):
   - Add `get_recent_exogenous_queries(limit=20)` and generate diverse search queries with negative-history constraints and Jaccard/URL dedup; fall back to `sediment_diffraction` if exhausted.
3. **Production Cleanup Utility (Dry-Run by Default)** (`scripts/close_looping_dreams.py`):
   - An explicit, authenticated operator script (dry-run unless `--apply` is passed) to inspect currently open looping dream threads (`249a894b`, `ad558eeb`, `2da98230`, `12dd9a13`, `79aed31e`, `8866cdef`, `297f5800`, `a5d820a8`, etc.), tag them `dream:closed`, and seed `dream_topic_closures` centroids so the echo motif is immediately repelled upon deployment.
   - Separate optional audit report for the 8+ duplicate `scar-monologue-insight` beliefs (review-only; no silent belief deletion).

---

## 6. Verification Matrix & Acceptance Criteria

### Automated Tests (Deterministic, Isolated SQLite, Provider Doubles)

Extend [test_dream_daemon.py](../../backend/tests/metabolisation/test_dream_daemon.py), [test_dream_topic_decision.py](../../backend/tests/metabolisation/test_dream_topic_decision.py), [test_dream_trigger_policy.py](../../backend/tests/metabolisation/test_dream_trigger_policy.py), and daily summary/email tests:

1. **Config SSOT regression test:** Parse `backend/config.yaml` with a duplicate-key-detecting YAML loader and assert zero duplicate top-level or `daemon:` keys.
2. **Diversity prior fix:** Verify `_resolve_dream_conversation` consumes `list[dict]` from `DreamLogRepository.get_recent()` and excludes threads hitting `dream_convo_max_recent_repeats` as well as `dream:closed` threads.
3. **Stagnation cursor & action rotation:** Assert an idle stagnant `active_convo_id` triggers `nomadic_synthesis` at most once per cooldown/new-message boundary, then rotates across eligible actions rather than repeating 100%.
4. **Non-dream seed sampling + bounded quota:** Seed an isolated DB with 120 dream messages and 10 older non-dream messages; verify `nomadic_synthesis` selects from the non-dream archive (not the latest 100 dream turns) and respects the `<= 1/20` `dream × dream` quota + `> 0.30` divergence gate.
5. **Persisted frame novelty gate & closed-topic repulsion:** Verify paraphrased prompts (high lexical/frame overlap or cosine `> 0.78` to a closed-topic centroid) are rejected, trigger seed resampling/action pivot, and never create a clone basin.
6. **Topic closure & 5 false-closure guards:** Verify `min_turns_before_close` blocks immediate silence-as-depth closure, 3 saturated low-drift turns trigger `terminal_diffraction` + `dream:closed` + `dream_topic_closures`, and `abstention=True` turns skip `memory_nodes` / `belief_metabolism` / `admit_candidate` while persisting `dream_metabolic_trace`.
7. **Daily summary & email attribution:** Verify dream conversations render as `[Autonomous Dream ...]` / `DREAM PROMPT:` rather than `HUMAN:`, and surface `abstention=true` closures and inert-turn counts explicitly.

### Repository Quality Gates (per [QUALITY.md](../../.agents/protocols/QUALITY.md))

- `uv run ruff check backend/`
- `uv run ruff format --check backend/`
- `uv run mypy` (all new modules must pass strict typing)
- `uv run pytest`
- `git diff --check` and verification that `backend/data/` remains free of test artifacts.

### Post-Deployment Production Health Criteria (48–72h Observation Window)

1. Action mix in `dream_log` spans >= 3 distinct dream action types across 12 consecutive cycles (no single action > 50%).
2. Zero duplicate queries/URLs across consecutive `exogenous_web_harvesting` probes.
3. Active dream threads close within `<= 12` messages with `dream:closed` tags and persisted `dream_topic_closures` rows, with zero newly cloned titles on the `silence/scar/fold/cut` cluster.
4. `conversation_metrics` across new dream turns show `avg_novelty` and `paskian_health` recovering above the pre-fix baseline (`0.00` / `0.037` on latest), while inert/abstained turns add zero `memory_nodes`.
5. Daily review emails on human-silent days contain zero `"The human posed..."` attributions and clearly separate autonomous dream explorations from human chats.

---

## 7. Open Decisions for Vasily Before Implementation

1. **Target topic length cap:** Should `dream_convo_hard_cap` default to **10–12 messages (5–6 cycles)** with `soft_cap = 8`, or a slightly wider **14 messages (7 cycles)**? (Recommended: `soft_cap = 8`, `hard_cap = 12`.)
2. **Rollout batching:** Implement **Phase 1 + Phase 2 together** before deploying to production (recommended, since Phase 2 supplies the closed-topic repulsion and metabolic inertness guard), or land Phase 1 first as an immediate hotfix PR?
3. **Corpus diffraction timing:** Include **Phase 3 (`sediment_diffraction` + query-diverse web probing)** in the same implementation sprint so `nomadic_synthesis` immediately gains the 100+ `perception_files` as a primary exploration partner, or defer Phase 3 to a follow-up PR?
4. **Cleanup of currently open looping threads & duplicate beliefs:** Once deployed, should we run the dry-run-checked cleanup script to close the 21 currently open dream threads (especially `249a894b`, `ad558eeb`, `a5d820a8`, etc.) with `dream:closed` centroids, and separately surface the duplicate `scar-monologue-insight` beliefs for review?
