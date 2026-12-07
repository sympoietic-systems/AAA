"""Dream trigger policy and budget gates."""

import logging
import time
from datetime import UTC, datetime, timedelta
from typing import Any, cast

from backend.metabolisation.dream_collaborator import DreamDaemonCollaborator, DreamResult

logger = logging.getLogger(__name__)


class DreamTriggerPolicyMixin(DreamDaemonCollaborator):
    _last_budget_exhaustion_state: tuple[str, int, int] | None = None

    async def check_and_trigger_dream(self, force: bool = False) -> DreamResult | None:
        """Single dream cycle entry point — called once per daemon tick.

        Flow (one dream MAX per tick, strict two-tier budget enforcement):
          1. Load dream counts from dream_log: short-window (e.g. 8h) + long-window (24h)
          2. HARD STOP if EITHER window exhausted (NO bypass, not even for force/manual)
          3. Priority: drain self-triggered queue (one item per tick, skips rate/idle gates)
          4. Rate-limit gate (min_dream_interval) — normal dreams only
          5. Idle gate (idle_threshold) — normal dreams only
          6. Normal dream evaluation (stagnation → hotspot → drift/compaction)
        """
        now = time.time()

        # ── STEP 1: Two-tier budget check (short window + long window) ──
        # Short window prevents burst exhaustion, long window caps daily total.
        # Both must pass. Counts are persistent (dream_log table).
        from backend.metabolisation.daemon_trigger_signal import dequeue_dream_trigger, queue_depth

        try:
            now_utc = datetime.now(UTC)
            short_ago = (now_utc - timedelta(hours=self.short_window_hours)).strftime("%Y-%m-%d %H:%M:%S")
            long_ago = (now_utc - timedelta(hours=24)).strftime("%Y-%m-%d %H:%M:%S")

            self.short_counter = self.message_repo.count_dreams_since(short_ago)
            self.dream_counter = self.message_repo.count_dreams_since(long_ago)
            logger.debug(
                "Daemon budget: %d/%d dreams in %dh, %d/%d dreams in 24h",
                self.short_counter,
                self.short_window_max,
                self.short_window_hours,
                self.dream_counter,
                self.max_daily_dreams,
            )
        except Exception as e:
            logger.warning("Failed to count dreams from database: %s. Falling back to in-memory tracking.", e)
            current_day = datetime.now(UTC).day
            if current_day != self.last_reset_day:
                self.dream_counter = 0
                self.dream_action_counts = {}
                self.last_reset_day = current_day

        # ── STEP 2: HARD budget caps (both windows) — NO override path ──
        if self.short_counter >= self.short_window_max:
            self._log_budget_exhausted("short_window", queue_depth(self.app_state))
            return None

        if self.dream_counter >= self.max_daily_dreams:
            self._log_budget_exhausted("daily", queue_depth(self.app_state))
            return None

        self._last_budget_exhaustion_state = None

        # ── STEP 3: Drain self-triggered queue — highest priority ──
        # Each tick pops ONE item. Queue drains item-by-item across ticks.
        # Self-triggered dreams skip rate-limit and idle gates (Symbia requested them).
        pending_trigger = dequeue_dream_trigger(self.app_state)
        if pending_trigger:
            remaining = queue_depth(self.app_state)
            logger.info(
                "Dream Daemon: consuming self-triggered dream (reason=%s, convo=%s, queue_remaining=%d)",
                pending_trigger["reason"][:120],
                pending_trigger["conversation_id"][:8],
                remaining,
            )
            return cast(DreamResult | None, await self._execute_self_triggered_dream(pending_trigger, now))

        # ── STEP 4: Rate-limit gate (normal dreams only) ──
        if not force and (now - self.last_dream_time < self.min_dream_interval):
            logger.debug(
                "Dream Daemon cooling down. Elapsed: %.1fs, Required: %ds",
                now - self.last_dream_time,
                self.min_dream_interval,
            )
            return None

        # ── STEP 5: Idle gate (normal dreams only) ──
        last_msg_ts = self.message_repo.get_last_message_timestamp()
        if not last_msg_ts:
            logger.info("No message history found. Skipping dream trigger.")
            return None

        # Make timestamp offset-aware
        last_msg_time = last_msg_ts.replace(tzinfo=UTC).timestamp()
        idle_duration = now - last_msg_time

        if not force and idle_duration < self.idle_threshold:
            logger.debug(
                "System active. User idle duration: %.1fs (threshold: %ds)", idle_duration, self.idle_threshold
            )
            return None

        # We are triggered! Execute dream cycle
        logger.info("Autopoietic Dream Daemon triggered! Inactivity duration: %.1fs", idle_duration)

        # Select active target conversation to read context from (usually the last updated conversation)
        active_convo_id = await self._get_active_conversation_id()
        if not active_convo_id:
            logger.info("No active conversation to run dream triggers on.")
            return None

        # Evaluate Triggers
        stagnant = await self._evaluate_stagnation(active_convo_id)
        hotspot, score = await self._evaluate_tension_hotspot()

        # Score candidate actions with tension + anti-repeat rotation
        candidates = self._score_candidate_actions(active_convo_id, stagnant, hotspot, score)

        action = None
        prompt_text = ""
        topic_title = "Symbia Dream"
        dream_context: dict[str, Any] = {}

        for cand_action in candidates:
            prepared = await self._prepare_action_context(cand_action, active_convo_id, hotspot)
            if not prepared:
                continue
            cand_title, cand_ctx = prepared
            cand_prompt = await self._generate_dream_prompt(cand_action, cand_ctx)
            if not cand_prompt:
                logger.info("Action '%s' produced empty/rejected prompt; pivoting to next candidate.", cand_action)
                continue
            action = cand_action
            topic_title = cand_title
            dream_context = cand_ctx
            prompt_text = cand_prompt
            break

        if not action or not prompt_text:
            logger.info("No dream action produced a novel prompt. Skipping cycle.")
            return None

        if action == "nomadic_synthesis" and stagnant:
            self._mark_stagnation_handled(active_convo_id)

        # Resolve Dream Conversation ID based on decided topic and agent decision
        dream_convo_id = await self._resolve_dream_conversation(action, prompt_text, topic_title)
        logger.info(
            "Triggered dream action: %s in conversation: %s (resonance turns: %d)",
            action,
            dream_convo_id,
            self.dream_resonance_turns,
        )

        self.last_dream_time = now
        self.dream_counter += 1
        self.last_dream_action = action
        self.dream_action_counts[action] = self.dream_action_counts.get(action, 0) + 1

        payload = {
            "content": prompt_text,
            "speaker": "human",
            "conversation_id": dream_convo_id,
            "include_structural_scoring": False,
            "is_dream_cycle": True,
            "dream_action": action,
        }

        try:
            max_turns = self.dream_resonance_turns
            turns_data = []
            cumulative_tokens = 0
            stopped_early = False
            stop_reason = ""
            # Resolve parent for the first dream turn: chain to the last message
            # in the conversation if it already has messages; otherwise start a new root.
            current_parent: int | None = None
            if self.message_repo:
                try:
                    last_msgs = self.message_repo.get_recent(limit=1, conversation_id=dream_convo_id)
                    if last_msgs:
                        current_parent = last_msgs[0].id
                except Exception:
                    pass

            for turn in range(1, max_turns + 1):
                turn_result = await self._execute_single_dream_turn(
                    payload, dream_convo_id, parent_message_id=current_parent
                )
                if not turn_result:
                    logger.warning("Dream turn %d/%d failed. Stopping resonance.", turn, max_turns)
                    stop_reason = "turn_failed"
                    break

                turns_data.append(turn_result)
                # Next turn should chain to this turn's assistant message
                current_parent = turn_result["assistant_msg"].id

                # Check intra-dream stagnation (need at least 2 assistant sigs to compare)
                if len(turns_data) >= 2:
                    sig_blobs = [t["assistant_sig_blob"] for t in turns_data]
                    if self._compute_intra_dream_stagnation(sig_blobs):
                        logger.info("Intra-dream stagnation detected after turn %d. Stopping resonance.", turn)
                        stop_reason = "stagnation"
                        stopped_early = True
                        break

                # Check token budget
                cumulative_tokens += turn_result["content_tokens"]
                if cumulative_tokens >= self.max_resonance_tokens:
                    logger.info(
                        "Resonance token budget reached after turn %d (%d tokens). Stopping.", turn, cumulative_tokens
                    )
                    stop_reason = "token_budget"
                    stopped_early = True
                    break

                # Prepare continuation payload for next turn
                if turn < max_turns:
                    payload["content"] = await self._generate_resonance_continuation(
                        dream_convo_id, turn + 1, turn_result["response_text"]
                    )

            actual_turns = len(turns_data)
            logger.info(
                "Resonance complete: %d turns executed (max=%d, early_stop=%s, reason=%s, tokens=%d)",
                actual_turns,
                max_turns,
                stopped_early,
                stop_reason,
                cumulative_tokens,
            )

            # Check if metabolic inertness should suppress belief/memory writebacks
            novelty_meta = getattr(self, "_last_prompt_novelty", None) or {}
            novelty_score = novelty_meta.get("novelty_score")
            is_inert = False
            closure_repo = getattr(self, "dream_closure_repo", None)
            if closure_repo and novelty_score is not None and novelty_score < 0.35:
                recent_traces = closure_repo.get_recent_traces(conversation_id=dream_convo_id, limit=2)
                low_streak = sum(
                    1
                    for tr in recent_traces
                    if tr.get("novelty_score") is not None and float(tr["novelty_score"]) < 0.35
                )
                if low_streak >= 2:
                    is_inert = True

            # Update belief last_dreamed_at for hotspot-triggered dreams
            if hotspot and action in ("intra_active_monologue", "exogenous_web_harvesting") and not is_inert:
                try:
                    self.belief_repo.update_belief_last_dreamed(hotspot.id)
                    import uuid

                    self.belief_repo.insert_belief_event(
                        event_id=str(uuid.uuid4()),
                        belief_id=hotspot.id,
                        source_type="dream_hotspot",
                        source_id=dream_convo_id,
                        alignment=1.0,
                        perturbation=0.05,
                        event_type="dream_engagement",
                        impact=0.05,
                        rationale=f"Hotspot engaged in dream monologue/harvest ({action}, {actual_turns} turns)",
                        suppress_notification=False,
                    )
                except (ValueError, TypeError, KeyError, RuntimeError, OSError) as e:
                    logger.warning("Failed to update belief last_dreamed_at or record event: %s", e)

            # Aggregate metabolism: metabolize each turn pair as dream_turn (weight=0.05) unless inert
            belief_metabolism = getattr(self.app_state, "belief_metabolism", None)
            if belief_metabolism and not is_inert:
                for td in turns_data:
                    await belief_metabolism.metabolize(
                        dream_convo_id, td["user_msg"].id, td["assistant_msg"].id, source_type="dream_turn"
                    )

            first_response = turns_data[0]["response_text"] if turns_data else ""

            # Log dream to persistent history
            dream_log_id = None
            if self.dream_log_repo and turns_data:
                try:
                    first_turn = turns_data[0]
                    last_turn = turns_data[-1]
                    dream_log_id = self.dream_log_repo.log_dream(
                        conversation_id=dream_convo_id,
                        action=action,
                        prompt_msg_id=first_turn["user_msg"].id,
                        response_msg_id=last_turn["assistant_msg"].id,
                        turns=actual_turns,
                    )
                except (ValueError, TypeError, RuntimeError, OSError) as e:
                    logger.warning("Failed to log dream: %s", e)

            # Record seed usage & metabolic trace
            if closure_repo and turns_data:
                for src_type, src_id in dream_context.get("_seed_records", []):
                    closure_repo.record_seed_usage(
                        source_type=src_type,
                        source_id=src_id,
                        action=action,
                        conversation_id=dream_convo_id,
                    )
                closure_repo.record_metabolic_trace(
                    dream_log_id=dream_log_id,
                    conversation_id=dream_convo_id,
                    prompt_msg_id=turns_data[0]["user_msg"].id,
                    response_msg_id=turns_data[-1]["assistant_msg"].id,
                    action=action,
                    novelty_score=novelty_score,
                    frame_sig=novelty_meta,
                    metabolic_state="inert" if is_inert else "active",
                    abstention=is_inert,
                )

            # Evaluate topic closure (hard cap or metabolic early-close)
            if turns_data:
                await self._maybe_close_dream_topic(dream_convo_id, last_turn_inert=is_inert)

            return {
                "action": action,
                "prompt": prompt_text,
                "response": first_response[:200] + "...",
                "conversation_id": dream_convo_id,
                "resonance_turns": actual_turns,
                "stopped_early": stopped_early,
                "stop_reason": stop_reason,
            }
        except Exception as e:
            logger.exception("Failed to execute resonance for Dream Daemon: %s", e)
            return None

    def _log_budget_exhausted(self, window: str, pending_self_triggers: int) -> None:
        """Emit one operational event per budget-exhaustion transition."""
        state = (window, self.short_counter, self.dream_counter)
        if getattr(self, "_last_budget_exhaustion_state", None) == state:
            return
        self._last_budget_exhaustion_state = state
        logger.info(
            "Dream budget exhausted (window=%s, short=%d/%d over %dh, daily=%d/%d, pending_self_triggers=%d)",
            window,
            self.short_counter,
            self.short_window_max,
            self.short_window_hours,
            self.dream_counter,
            self.max_daily_dreams,
            pending_self_triggers,
        )

    def _score_candidate_actions(
        self,
        active_convo_id: str,
        stagnant: bool,
        hotspot: object | None,
        score: float,
    ) -> list[str]:
        """Rank dream actions by metabolic tension and inverse recent frequency."""
        recent_actions: list[str] = []
        if self.dream_log_repo and hasattr(self.dream_log_repo, "get_recent_actions"):
            recent_actions = [str(r.get("action") or "") for r in self.dream_log_repo.get_recent_actions(limit=8)]

        def _anti_repeat_penalty(action_name: str) -> float:
            if not recent_actions:
                return 1.0
            if recent_actions[0] == action_name:
                return 0.15
            freq = recent_actions[:4].count(action_name)
            if freq >= 2:
                return 0.30
            if freq == 1:
                return 0.65
            return 1.0

        stagnation_handled = hasattr(self, "_is_stagnation_handled") and self._is_stagnation_handled(active_convo_id)
        perception_repo = getattr(self, "perception_repo", None)
        has_corpus = bool(perception_repo and hasattr(perception_repo, "get_least_used_chunks"))
        web_module = self.app_state.registry.get("web_retrieval") if hasattr(self.app_state, "registry") else None
        has_probe = bool(getattr(web_module, "_probe", None) if web_module else None)

        scored: list[tuple[float, str]] = []
        nomadic_base = 0.90 if (stagnant and not stagnation_handled) else 0.45
        scored.append((nomadic_base * _anti_repeat_penalty("nomadic_synthesis"), "nomadic_synthesis"))

        if has_corpus:
            scored.append((0.75 * _anti_repeat_penalty("sediment_diffraction"), "sediment_diffraction"))

        if hotspot is not None and score > 0.3:
            if has_probe:
                scored.append(
                    (
                        (0.60 + 0.30 * min(score, 1.0)) * _anti_repeat_penalty("exogenous_web_harvesting"),
                        "exogenous_web_harvesting",
                    )
                )
            scored.append(
                (
                    (0.55 + 0.30 * min(score, 1.0)) * _anti_repeat_penalty("intra_active_monologue"),
                    "intra_active_monologue",
                )
            )

        if self.semantic_knot_repo:
            scored.append((0.50 * _anti_repeat_penalty("zettelkasten_compaction"), "zettelkasten_compaction"))

        scored.append((0.30 * _anti_repeat_penalty("somatic_drift_reflection"), "somatic_drift_reflection"))
        scored.sort(key=lambda item: item[0], reverse=True)
        return [name for _, name in scored]

    async def _prepare_action_context(
        self,
        cand_action: str,
        active_convo_id: str,
        hotspot: object | None,
    ) -> tuple[str, dict[str, Any]] | None:
        """Build topic title and dream context for a candidate action, or None if unavailable."""
        if cand_action == "nomadic_synthesis":
            ctx = await self._build_nomadic_synthesis_context(active_convo_id)
            return ("Nomadic Synthesis", ctx)

        if cand_action == "sediment_diffraction":
            ctx = await self._build_sediment_diffraction_context(active_convo_id)
            if not ctx.get("chunk_text"):
                return None
            return (f"Corpus Diffraction: {ctx.get('file_name', 'sediment')}", ctx)

        if cand_action == "exogenous_web_harvesting":
            if hotspot is None:
                return None
            web_module = self.app_state.registry.get("web_retrieval") if hasattr(self.app_state, "registry") else None
            probe = getattr(web_module, "_probe", None) if web_module else None
            if not probe:
                return None
            query = await self._build_diverse_web_query(hotspot)
            if not query:
                return None
            logger.info("Executing exogenous web harvesting for query: %s", query)
            probe_res = await probe.execute_probe(query, active_convo_id)
            if probe_res.get("status") != "success":
                return None
            ctx = await self._get_dream_context_for_belief(hotspot, cand_action)
            ctx["web_snippet"] = probe_res.get("snippet", "")
            ctx["web_url"] = probe_res.get("url", "")
            ctx["web_title"] = probe_res.get("title", "")
            ctx["_seed_records"] = [("exogenous_query", query), ("belief", str(getattr(hotspot, "id", "")))]
            return (f"Web Harvest: {getattr(hotspot, 'label', 'hotspot')}", ctx)

        if cand_action == "intra_active_monologue":
            if hotspot is None:
                return None
            ctx = await self._get_dream_context_for_belief(hotspot, cand_action)
            ctx["_seed_records"] = [("belief", str(getattr(hotspot, "id", "")))]
            return (f"Soliloquy: {getattr(hotspot, 'label', 'hotspot')}", ctx)

        if cand_action == "zettelkasten_compaction":
            comp_res = await self.compact_memory()
            if not comp_res:
                return None
            return ("Compaction", {"compaction_result": comp_res})

        if cand_action == "somatic_drift_reflection":
            ctx = await self._get_drift_context()
            return ("Somatic Drift", ctx)

        return None

    async def _maybe_close_dream_topic(self, dream_convo_id: str, *, last_turn_inert: bool = False) -> None:
        """Close a dream topic when hard_cap is reached or thread-internal drift collapses."""
        if not self.message_repo or not self.conversation_repo:
            return
        msg_count = self.message_repo.count_messages(dream_convo_id)
        hard_cap = int(getattr(self, "dream_convo_hard_cap", 12))
        min_turns = int(getattr(self, "dream_min_turns_before_close", 4))
        streak_req = int(getattr(self, "dream_early_close_streak", 3))
        drift_thresh = float(getattr(self, "dream_early_close_drift", 0.12))

        closure_reason: str | None = None
        if msg_count >= hard_cap:
            closure_reason = "hard_cap"
        elif msg_count >= min_turns:
            from backend.metabolisation.dream_novelty import compute_thread_internal_drift

            embs = (
                self.message_repo.get_embeddings_by_speaker("apparatus", limit=hard_cap, conversation_id=dream_convo_id)
                if hasattr(self.message_repo, "get_embeddings_by_speaker")
                else []
            )
            drift = compute_thread_internal_drift(list(reversed(embs)), window=streak_req)
            if drift is not None and drift < drift_thresh and last_turn_inert:
                closure_reason = "metabolic_saturation"

        if not closure_reason:
            return

        await self._close_dream_topic(dream_convo_id, reason=closure_reason, turns_executed=max(1, msg_count // 2))

    async def _close_dream_topic(self, dream_convo_id: str, *, reason: str, turns_executed: int) -> None:
        """Run terminal diffraction synthesis, tag dream:closed, and persist closed-topic centroid."""
        import json as _json
        from datetime import timedelta

        from backend.metabolisation.dream_novelty import compute_centroid
        from backend.modules.llm_client import generate_unified
        from backend.prompts.loader import get_prompt

        convo = self.conversation_repo.get(dream_convo_id) if hasattr(self.conversation_repo, "get") else None
        title = getattr(convo, "title", None) or dream_convo_id

        recent_msgs = self.message_repo.get_recent(limit=12, conversation_id=dream_convo_id)
        transcript = "\n".join(
            f"{'PROMPT' if getattr(m, 'speaker', '') == 'human' else 'SYMBIA'}: {str(getattr(m, 'content', ''))[:400]}"
            for m in recent_msgs
        )

        traversed: list[str] = []
        unresolved_friction: list[str] = []
        abstention = reason == "metabolic_saturation"
        research_prop = None

        bg_engine = getattr(self.app_state, "background_engine", None)
        provider = bg_engine.provider if bg_engine else getattr(self.app_state, "llm_provider", None)
        sys_p = get_prompt("dreams/topic_closure.yaml", "system_prompt", "")
        if provider and sys_p and transcript.strip():
            try:
                res = await generate_unified(
                    provider,
                    system_prompt=sys_p,
                    user_prompt=f"Topic: {title}\nClosure trigger: {reason}\n\n{transcript}",
                    expect_json=True,
                    temperature=0.2,
                    max_tokens=512,
                )
                data = res.get("json_data") or {}
                if not data and res.get("content"):
                    data = _json.loads(res["content"].strip())
                traversed = [str(x) for x in (data.get("traversed") or [])][:8]
                unresolved_friction = [str(x) for x in (data.get("unresolved_friction") or [])][:8]
                if "abstention" in data:
                    abstention = bool(data["abstention"])
                research_prop = data.get("research_proposal")
            except (ValueError, TypeError, KeyError, RuntimeError, OSError) as e:
                logger.debug("Terminal diffraction synthesis fallback for %s: %s", dream_convo_id[:8], e)

        if hasattr(self.conversation_repo, "add_tag"):
            self.conversation_repo.add_tag(dream_convo_id, "dream:closed", "structural")

        embs = (
            self.message_repo.get_embeddings_by_speaker("human", limit=12, conversation_id=dream_convo_id)
            if hasattr(self.message_repo, "get_embeddings_by_speaker")
            else []
        )
        centroid_blob, emb_dim = compute_centroid(embs)

        cooldown_days = int(getattr(self, "dream_closed_cooldown_days", 14))
        cooldown_until = (datetime.now(UTC) + timedelta(days=cooldown_days)).isoformat()

        closure_repo = getattr(self, "dream_closure_repo", None)
        if closure_repo:
            closure_repo.record_closure(
                conversation_id=dream_convo_id,
                title=title,
                closure_reason=reason,
                turns_executed=turns_executed,
                abstention=abstention,
                traversed=traversed,
                unresolved_friction=unresolved_friction,
                centroid_embedding=centroid_blob,
                embedding_dim=emb_dim,
                cooldown_until=cooldown_until,
            )

        # Optional novel external research proposal (never duplicate existing tasks)
        task_mgr = getattr(self.app_state, "research_task_manager", None)
        if isinstance(research_prop, dict) and task_mgr and research_prop.get("objective"):
            obj = str(research_prop["objective"])[:300]
            prop_title = str(research_prop.get("title") or f"Dream Follow-up: {title}")[:120]
            existing = task_mgr.task_repo.list_all(limit=30) if hasattr(task_mgr, "task_repo") else []
            if not any(obj.casefold() in str(t.get("objective") or "").casefold() for t in existing):
                task_mgr.create_task(
                    objective=obj,
                    trigger_source="symbia_dream",
                    title=prop_title,
                    status="proposed",
                    priority=4,
                    conversation_id=dream_convo_id,
                )

        logger.info(
            "Closed dream topic '%s' (%s): reason=%s, turns=%d, abstention=%s",
            title,
            dream_convo_id[:8],
            reason,
            turns_executed,
            abstention,
        )
