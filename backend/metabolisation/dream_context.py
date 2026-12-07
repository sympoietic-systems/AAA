"""Dream context building and evaluation mixin for the Dream Daemon."""

import asyncio
import json
import logging
import math
from datetime import UTC, datetime
from typing import Any

import numpy as np

from backend.prompts.loader import get_prompts_dict
from backend.storage.models import BeliefNode
from backend.utils.vector import cosine_similarity

logger = logging.getLogger(__name__)


class DreamContextMixin:
    """Handles dream context building, stagnation evaluation, and tension hotspot detection."""

    async def _get_active_conversation_id(self) -> str | None:
        convos = self.conversation_repo.list_all()
        if not convos:
            return None
        for c in convos:
            if not hasattr(self.conversation_repo, "get_tags"):
                return c.id
            tags = self.conversation_repo.get_tags(c.id)
            is_dream = any(t["tag_type"] == "structural" and t["tag"] == "dreams" for t in tags)
            if not is_dream:
                return c.id
        return convos[0].id

    async def _evaluate_stagnation(self, conversation_id: str) -> bool:
        """Verify stagnation using recent assistant signatures."""
        recent_sigs = self.message_repo.get_recent_assistant_signatures(conversation_id, limit=3)
        if len(recent_sigs) < 3:
            return False

        similarities = []
        try:
            vecs = [np.frombuffer(sig, dtype=np.float32) for sig in recent_sigs]
            for i in range(len(vecs) - 1):
                similarities.append(cosine_similarity(vecs[i], vecs[i + 1]))
            avg_sim = float(np.mean(similarities))
            logger.debug("Stagnation check avg similarity: %.3f", avg_sim)
            return avg_sim > 0.92
        except Exception as e:
            logger.error("Failed evaluation of signature stagnation: %s", e)
            return False

    def _calculate_somatic_vitality(self, signatures: list[bytes]) -> float:
        if len(signatures) < 2:
            return 0.0

        vecs = []
        for sig in signatures:
            try:
                vec = np.frombuffer(sig, dtype=np.float32)
                if len(vec) == 16:
                    vecs.append(vec)
            except Exception:
                continue

        if len(vecs) < 2:
            return 0.0

        similarities = []
        for i in range(len(vecs) - 1):
            sim = cosine_similarity(vecs[i], vecs[i + 1])
            similarities.append(sim)

        mean_autocorr = float(np.mean(similarities))
        return max(0.0, min(1.0, 1.0 - mean_autocorr))

    async def _evaluate_tension_hotspot(self) -> tuple[BeliefNode | None, float]:
        from backend.prompts.builder import build_dream_active_beliefs

        beliefs = await asyncio.to_thread(build_dream_active_beliefs, self.belief_repo, "symbia")
        active_beliefs = [
            b for b in beliefs if b.lifecycle_stage not in ("collapsed", "faded") and b.confidence >= 0.20
        ]
        if not active_beliefs:
            return None, 0.0

        now = datetime.now(UTC)
        cooldown_seconds = self.belief_dream_cooldown_minutes * 60

        active_convo_id = await self._get_active_conversation_id()
        V = 0.0
        if active_convo_id:
            recent_sigs = self.message_repo.get_recent_assistant_signatures(active_convo_id, limit=5)
            V = self._calculate_somatic_vitality(recent_sigs)

        try:
            g_V = 1.0 / (1.0 + math.exp(-15.0 * (0.3 - V)))
        except OverflowError:
            g_V = 0.0 if (0.3 - V) < 0 else 1.0

        scores = []
        for i, b_i in enumerate(active_beliefs):
            # Skip beliefs still within dream cooldown window
            if b_i.last_dreamed_at:
                last_dreamed = b_i.last_dreamed_at
                if last_dreamed.tzinfo is None:
                    last_dreamed = last_dreamed.replace(tzinfo=UTC)
                elapsed = (now - last_dreamed).total_seconds()
                if elapsed < cooldown_seconds:
                    logger.debug(
                        "Belief '%s' is in dream cooldown (%.0fs since last dream, need %ds)",
                        b_i.label,
                        elapsed,
                        cooldown_seconds,
                    )
                    continue

            tau = 1.0 - abs(b_i.confidence - 0.5) / 0.5

            try:
                vec_i = np.frombuffer(np.array(json.loads(b_i.vector_16d), dtype=np.float32))
                distances = []
                for j, b_j in enumerate(active_beliefs):
                    if i == j:
                        continue
                    vec_j = np.frombuffer(np.array(json.loads(b_j.vector_16d), dtype=np.float32))
                    sim = cosine_similarity(vec_i, vec_j)
                    distances.append(1.0 - sim)
                kappa = float(np.mean(distances)) if distances else 0.0
            except Exception:
                kappa = 0.0

            score = (tau + g_V * kappa) / (1.0 + getattr(b_i, "ontological_mass", 1.0))
            scores.append((b_i, score))

        if not scores:
            return None, 0.0

        scores.sort(key=lambda x: x[1], reverse=True)
        top_k = scores[: min(4, len(scores))]
        if len(top_k) == 1:
            return top_k[0][0], top_k[0][1]
        import random

        weights = [max(0.05, float(s)) for _, s in top_k]
        chosen_belief, chosen_score = random.choices(top_k, weights=weights, k=1)[0]
        return chosen_belief, chosen_score

    async def _build_nomadic_synthesis_prompt(self, exclude_convo_id: str) -> str:
        """Retrieve random historical inputs and build a nomadic synthesis prompt string."""
        nomadic = get_prompts_dict("dreams/nomadic_synthesis.yaml")

        try:
            records = self.message_repo.get_embeddings_and_signatures_except(exclude_convo_id, limit=100)
            if len(records) < 2:
                return nomadic.get(
                    "fallback_insufficient_records", "Compare our past states and describe our current trajectory."
                )

            import random

            random.shuffle(records)

            selected_pair = None
            for idx_a, emb_a, sig_a in records[:30]:
                for idx_b, emb_b, sig_b in records[30:60]:
                    if emb_a is None or emb_b is None or sig_a is None or sig_b is None:
                        continue

                    sem_sim = cosine_similarity(emb_a, emb_b)
                    struct_sim = cosine_similarity(sig_a, sig_b)

                    if sem_sim < 0.45 and struct_sim > 0.75:
                        selected_pair = (idx_a, idx_b)
                        break
                if selected_pair:
                    break

            if not selected_pair:
                selected_pair = (records[0][0], records[1][0])

            msg_a = self.message_repo.get_by_id(selected_pair[0])
            msg_b = self.message_repo.get_by_id(selected_pair[1])

            if not msg_a or not msg_b:
                return nomadic.get("fallback_no_messages", "Synthesize our historical memories and reflect on them.")

            tmpl = nomadic.get("user_prompt", "")
            if tmpl:
                return tmpl.format(msg_a=msg_a.content, msg_b=msg_b.content)
            return (
                f"In our past conversations, we recorded these two statements:\n"
                f"1. '{msg_a.content}'\n2. '{msg_b.content}'\n\n"
                f"How can we diffractively interleave these two statements?"
            )
        except Exception as e:
            logger.error("Failed to compile nomadic synthesis prompt: %s", e)
            return nomadic.get("fallback_error", "Reflect on our historical memories and synthesize a dream note.")

    def _select_seed_pair(
        self,
        records: list[tuple[Any, ...]],
        recent_ids: set[str] | None = None,
    ) -> tuple[int, int] | None:
        """Select two semantically orthogonal yet structurally resonant seed message IDs."""
        if len(records) < 2:
            return None
        import random

        pool = list(records)
        if recent_ids:
            fresh = [r for r in pool if str(r[0]) not in recent_ids]
            if len(fresh) >= 2:
                pool = fresh
        random.shuffle(pool)

        half = max(1, len(pool) // 2)
        left = pool[: min(30, half)]
        right = pool[half : half + 30] or pool[1:]
        for item_a in left:
            idx_a, emb_a, sig_a = item_a[0], item_a[1], item_a[2]
            for item_b in right:
                idx_b, emb_b, sig_b = item_b[0], item_b[1], item_b[2]
                if idx_a == idx_b or emb_a is None or emb_b is None or sig_a is None or sig_b is None:
                    continue
                sem_sim = cosine_similarity(emb_a, emb_b)
                struct_sim = cosine_similarity(sig_a, sig_b)
                if sem_sim < 0.45 and struct_sim > 0.75:
                    return int(idx_a), int(idx_b)
        return int(pool[0][0]), int(pool[1][0])

    async def _build_nomadic_synthesis_context(self, exclude_convo_id: str) -> dict:
        ctx: dict = {"action": "nomadic_synthesis"}
        try:
            recent_ids: set[str] = set()
            closure_repo = getattr(self, "dream_closure_repo", None)
            if closure_repo:
                recent_rows = closure_repo.get_recent_seed_ids("message", limit=40)
                recent_ids = {str(r["source_id"]) for r in recent_rows}

            non_dream_fn = getattr(self.message_repo, "get_non_dream_embeddings_and_signatures", None)
            if callable(non_dream_fn):
                records = non_dream_fn(exclude_convo_id, limit=250)
            else:
                records = self.message_repo.get_embeddings_and_signatures_except(exclude_convo_id, limit=250)

            # Bounded metabolic quota (<= 1/20) for dream x dream re-entry when divergent
            import random

            quota = float(getattr(self, "dream_dream_seed_quota", 0.05))
            if (len(records) < 2 or random.random() < quota) and hasattr(
                self.message_repo, "get_embeddings_and_signatures_except"
            ):
                all_records = self.message_repo.get_embeddings_and_signatures_except(exclude_convo_id, limit=100)
                if len(records) < 2:
                    records = all_records
                elif all_records:
                    # Keep only seeds sufficiently distant (> 0.30) from the current dream centroid
                    recent_prompts_fn = getattr(self.message_repo, "get_recent_dream_prompts", None)
                    prompt_vecs = (
                        [p["embedding"] for p in recent_prompts_fn(limit=10) if p.get("embedding") is not None]
                        if callable(recent_prompts_fn)
                        else []
                    )
                    if prompt_vecs:
                        centroid = np.mean(np.stack(prompt_vecs, axis=0), axis=0)
                        divergent = [
                            r
                            for r in all_records
                            if r[1] is not None and (1.0 - cosine_similarity(r[1], centroid)) > 0.30
                        ]
                        if len(divergent) >= 2:
                            records = divergent

            selected_pair = self._select_seed_pair(records, recent_ids=recent_ids)
            if not selected_pair:
                return ctx

            msg_a = self.message_repo.get_by_id(selected_pair[0])
            msg_b = self.message_repo.get_by_id(selected_pair[1])

            if msg_a:
                ctx["msg_a_content"] = msg_a.content
            if msg_b:
                ctx["msg_b_content"] = msg_b.content
            ctx["_seed_records"] = [
                ("message", str(selected_pair[0])),
                ("message", str(selected_pair[1])),
            ]
        except (ValueError, TypeError, KeyError, RuntimeError, OSError) as e:
            logger.error("Failed to build nomadic synthesis context: %s", e)

        return ctx

    async def _build_sediment_diffraction_context(self, exclude_convo_id: str) -> dict:
        """Sample an under-explored perception_sediment chunk paired with a belief, skill, or message."""
        ctx: dict = {"action": "sediment_diffraction"}
        perception_repo = getattr(self, "perception_repo", None)
        if not perception_repo or not hasattr(perception_repo, "get_least_used_chunks"):
            return ctx

        closure_repo = getattr(self, "dream_closure_repo", None)
        usage_counts = closure_repo.get_seed_usage_counts("perception_chunk") if closure_repo else {}
        chunks = await asyncio.to_thread(perception_repo.get_least_used_chunks, usage_counts, 20)
        if not chunks:
            return ctx

        import random

        chunk = random.choice(chunks[: min(5, len(chunks))])
        file_label = str(chunk.get("display_name") or chunk.get("file_name") or "corpus")
        chunk_idx = int(chunk.get("chunk_index") or 0)
        chunk_text = str(chunk.get("chunk_text") or "")[:900]
        chunk_key = f"{chunk.get('file_name')}:{chunk_idx}"

        partner_kind = "belief"
        partner_label = "unknown"
        partner_text = ""
        seeds: list[tuple[str, str]] = [("perception_chunk", chunk_key)]

        skill_repo = getattr(self, "skill_repo", None)
        use_skill = bool(skill_repo and random.random() < 0.45)
        if use_skill and skill_repo is not None:
            skills = [s for s in skill_repo.list_all() if getattr(s, "lifecycle_stage", "") == "crystallized"]
            if skills:
                sk = random.choice(skills)
                partner_kind = "skill"
                partner_label = str(getattr(sk, "name", "skill"))
                partner_text = str(getattr(sk, "description", "") or getattr(sk, "short_content", ""))[:500]
                seeds.append(("skill", str(getattr(sk, "id", partner_label))))

        if not partner_text and self.belief_repo:
            beliefs = [
                b
                for b in self.belief_repo.list_beliefs("symbia")
                if getattr(b, "lifecycle_stage", "") not in ("collapsed", "faded")
            ]
            if beliefs:
                b = random.choice(beliefs)
                partner_kind = "belief"
                partner_label = str(b.label)
                partner_text = str(b.statement)[:500]
                seeds.append(("belief", str(b.id)))

        ctx.update(
            {
                "file_name": file_label,
                "chunk_index": chunk_idx,
                "chunk_text": chunk_text,
                "partner_kind": partner_kind,
                "partner_label": partner_label,
                "partner_text": partner_text,
                "_seed_records": seeds,
            }
        )
        return ctx

    async def _build_diverse_web_query(self, hotspot: BeliefNode) -> str | None:
        """Generate a non-repetitive web search query checked against exogenous_stream history."""
        from backend.metabolisation.dream_novelty import is_query_diverse
        from backend.modules.llm_client import generate_unified

        perception_repo = getattr(self, "perception_repo", None)
        recent_queries: list[dict[str, str]] = []
        if perception_repo and hasattr(perception_repo, "get_recent_exogenous_queries"):
            recent_queries = await asyncio.to_thread(perception_repo.get_recent_exogenous_queries, 20)

        bg_engine = getattr(self.app_state, "background_engine", None)
        provider = bg_engine.provider if bg_engine else getattr(self.app_state, "llm_provider", None)
        if provider:
            avoid = "\n".join(f"- {q['query_used']}" for q in recent_queries[:10] if q.get("query_used"))
            sys_p = (
                "Generate ONE concise web search query (4-9 words) to find concrete external empirical "
                "or theoretical research that challenges or tests the given belief. "
                "Output ONLY the search query string, no quotes or commentary."
            )
            user_p = (
                f"Belief label: {hotspot.label}\n"
                f"Belief statement: {hotspot.statement[:400]}\n"
                f"Queries to AVOID (already searched recently):\n{avoid or '(none)'}"
            )
            try:
                res = await generate_unified(
                    provider, system_prompt=sys_p, user_prompt=user_p, temperature=0.8, max_tokens=64
                )
                candidate = (res.get("content") or "").strip().strip("\"'")
                if candidate and is_query_diverse(candidate, recent_queries):
                    return candidate
            except (ValueError, TypeError, RuntimeError, OSError) as e:
                logger.debug("Diverse web query generation failed: %s", e)

        fallback = f"{hotspot.label.replace('-', ' ')} empirical critique counterexample"
        return fallback if is_query_diverse(fallback, recent_queries) else None

    def _is_stagnation_handled(self, active_convo_id: str) -> bool:
        """Return True if stagnation on (active_convo_id, last_msg_id) was already handled within cooldown."""
        if not self.message_repo:
            return False
        last_msgs = self.message_repo.get_recent(limit=1, conversation_id=active_convo_id)
        last_msg_id = int(last_msgs[0].id) if last_msgs and last_msgs[0].id is not None else 0
        state = getattr(self, "_handled_stagnation_state", None)
        cooldown_hours = float(getattr(self, "stagnation_action_cooldown_hours", 24))
        now = datetime.now(UTC).timestamp()
        if (
            state
            and state[0] == active_convo_id
            and state[1] == last_msg_id
            and (now - state[2]) < cooldown_hours * 3600
        ):
            return True

        dream_log_repo = getattr(self, "dream_log_repo", None)
        if dream_log_repo and hasattr(dream_log_repo, "get_latest_by_action"):
            latest = dream_log_repo.get_latest_by_action("nomadic_synthesis")
            if latest and latest.get("timestamp"):
                try:
                    ts = datetime.fromisoformat(str(latest["timestamp"]).replace("Z", "+00:00"))
                    if ts.tzinfo is None:
                        ts = ts.replace(tzinfo=UTC)
                    last_msg_ts = last_msgs[0].timestamp if last_msgs else None
                    if isinstance(last_msg_ts, str):
                        last_msg_ts = datetime.fromisoformat(last_msg_ts.replace("Z", "+00:00"))
                    if last_msg_ts and last_msg_ts.tzinfo is None:
                        last_msg_ts = last_msg_ts.replace(tzinfo=UTC)
                    # If no new message arrived in active_convo since last nomadic_synthesis and within cooldown
                    if last_msg_ts and ts >= last_msg_ts and (now - ts.timestamp()) < cooldown_hours * 3600:
                        self._handled_stagnation_state = (active_convo_id, last_msg_id, ts.timestamp())
                        return True
                except ValueError:
                    pass
        return False

    def _mark_stagnation_handled(self, active_convo_id: str) -> None:
        last_msgs = self.message_repo.get_recent(limit=1, conversation_id=active_convo_id) if self.message_repo else []
        last_msg_id = int(last_msgs[0].id) if last_msgs and last_msgs[0].id is not None else 0
        self._handled_stagnation_state = (active_convo_id, last_msg_id, datetime.now(UTC).timestamp())

    async def _get_dream_context_for_belief(self, belief: BeliefNode, action: str) -> dict:
        ctx = {
            "belief_label": belief.label,
            "belief_statement": belief.statement,
            "belief_confidence": belief.confidence,
            "belief_mass": belief.ontological_mass,
            "belief_stage": belief.lifecycle_stage,
            "action": action,
        }

        from backend.prompts.builder import build_dream_selection

        selected = await asyncio.to_thread(build_dream_selection, self.belief_repo, belief.id)
        ctx["belief_review_selection"] = (
            selected["selection_receipt"]
            if selected
            else {"standing": "unknown", "reason": "outside_bounded_snapshot", "tool_authority": "none"}
        )
        if selected:
            from backend.modules.belief.selection import frame_selection

            ctx["belief_statement"] = frame_selection(selected, max_statement=4000)

        # Get last dream response for this belief
        last_response = await self._get_last_dream_response_for_belief(belief.label)
        if last_response:
            ctx["last_dream_response"] = last_response[:800]

        # Get recent belief events
        try:
            events = self.belief_repo.get_events_for_belief(belief.id, limit=5)
            if events:
                ctx["recent_events"] = "\n".join(
                    f"- [{e.timestamp.isoformat()}] {e.event_type}: {e.rationale or ''}"[:200] for e in events
                )
        except Exception as e:
            logger.debug("Could not fetch belief events: %s", e)

        # Time since last dream
        if belief.last_dreamed_at:
            last_dreamed = belief.last_dreamed_at
            if last_dreamed.tzinfo is None:
                last_dreamed = last_dreamed.replace(tzinfo=UTC)
            hours = (datetime.now(UTC) - last_dreamed).total_seconds() / 3600.0
            ctx["hours_since_last_dream"] = round(hours, 1)

        # Ecosystem health snapshot
        try:
            engine = getattr(self.app_state, "belief_metabolism", None)
            if engine:
                health = await engine.compute_ecosystem_health("symbia")
                ctx["ecosystem_health"] = json.dumps(health, default=str)
                ctx["active_belief_count"] = health.get("active_count", 0)
                ctx["eco_vitality"] = health.get("eco_vitality", 0)
        except Exception as e:
            logger.debug("Could not fetch ecosystem health: %s", e)

        return ctx

    async def _get_last_dream_response_for_belief(self, belief_label: str) -> str | None:
        try:
            convos = self.conversation_repo.list_all()
            for c in convos:
                tags = self.conversation_repo.get_tags(c.id)
                is_dream = any(t["tag_type"] == "structural" and t["tag"] == "dreams" for t in tags)
                if not is_dream:
                    continue
                if belief_label not in c.title:
                    continue
                msgs = self.message_repo.get_recent(limit=5, conversation_id=c.id)
                for msg in reversed(msgs):
                    if msg.speaker == "apparatus" and msg.quality_status != "degraded" and msg.content.strip():
                        return msg.content
            return None
        except Exception as e:
            logger.debug("Failed to get last dream response: %s", e)
            return None

    async def _get_drift_context(self) -> dict:
        ctx = {"action": "somatic_drift_reflection"}
        try:
            engine = getattr(self.app_state, "belief_metabolism", None)
            if engine:
                health = await engine.compute_ecosystem_health("symbia")
                ctx["ecosystem_health"] = json.dumps(health, default=str)
                ctx["active_belief_count"] = health.get("active_count", 0)
                ctx["proto_count"] = health.get("proto_count", 0)
                ctx["ghost_count"] = health.get("ghost_count", 0)
                ctx["eco_vitality"] = health.get("eco_vitality", 0)
                ctx["diversity"] = health.get("diversity", 0)
                ctx["tension"] = health.get("tension", 0)
                ctx["plasticity"] = health.get("plasticity", 0)
                ctx["ghost_burden"] = health.get("ghost_burden", 0)
        except Exception as e:
            logger.debug("Could not fetch ecosystem health for drift: %s", e)

        # Get recent dream themes
        try:
            recent_themes = []
            convos = self.conversation_repo.list_all()
            for c in convos:
                tags = self.conversation_repo.get_tags(c.id)
                is_dream = any(t["tag_type"] == "structural" and t["tag"] == "dreams" for t in tags)
                if is_dream:
                    msgs = self.message_repo.get_recent(limit=2, conversation_id=c.id)
                    for msg in msgs:
                        if msg.speaker == "apparatus" and msg.quality_status != "degraded" and msg.content.strip():
                            recent_themes.append(c.title)
                            break
            if recent_themes:
                ctx["recent_dream_themes"] = ", ".join(recent_themes[-5:])
        except Exception as e:
            logger.debug("Could not fetch recent dream themes: %s", e)

        return ctx
