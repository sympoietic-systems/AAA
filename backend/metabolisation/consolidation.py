"""Conversation consolidation mixin for the Dream Daemon."""

import logging
from datetime import UTC, datetime

from backend.metabolisation.sedimentation import (
    build_compact_node_summary,
    merge_nodes,
    parse_sedimentation_yaml,
)

logger = logging.getLogger(__name__)


def format_messages_text(messages: list, *, is_dream: bool = False) -> str:
    """Format message objects into 'Human: ...' / 'Dream Prompt: ...' / 'Agent: ...' text blocks."""
    formatted_lines = []
    prompt_label = "Dream Prompt" if is_dream else "Human"
    for msg in messages:
        speaker_label = prompt_label if msg.speaker == "human" else "Agent"
        formatted_lines.append(f"{speaker_label}: {msg.content}")
    return "\n".join(formatted_lines)


async def generate_human_summary_text(bg_engine, messages: list) -> str:
    """Run the conversation_summary action on formatted messages and return prose summary.

    Shared by the daemon (during full consolidation) and the on-demand API endpoint.
    """
    messages_text = format_messages_text(messages)
    result = await bg_engine.run("conversation_summary", {"text": messages_text})
    return result.get("content", "").strip()


class ConsolidationMixin:
    """Handles pending conversation consolidation, re-consolidation, and diffractive tag syncing."""

    async def consolidate_pending_conversations(self) -> None:
        if not self.conversation_repo or not self.checkpoint_repo:
            return

        memory_node_repo = getattr(self.app_state, "memory_node_repo", None)

        convs = self.conversation_repo.list_all()
        for c in convs:
            if not c.id or not c.id.strip():
                logger.warning("Skipping consolidation for conversation with invalid ID: %s", c.id)
                continue
            needs_reconsolidation = False

            # Backfill: parse existing checkpoint summaries into memory nodes (no LLM cost)
            if memory_node_repo:
                existing_nodes = memory_node_repo.get_nodes(c.id)
                if not existing_nodes:
                    checkpoint = self.checkpoint_repo.get_latest(c.id)
                    if checkpoint and checkpoint.get("summary", "").strip():
                        parsed_nodes, _ = parse_sedimentation_yaml(checkpoint["summary"])
                        if parsed_nodes:
                            try:
                                checkpoint_id = checkpoint["id"]
                                memory_node_repo.delete_by_checkpoint(checkpoint_id)
                                memory_node_repo.save_nodes(c.id, checkpoint_id, parsed_nodes)
                                self._sync_diffractive_tags(c.id, parsed_nodes)
                                logger.info(
                                    "Backfilled %d memory nodes from existing checkpoint for %s",
                                    len(parsed_nodes),
                                    c.id,
                                )
                                continue
                            except Exception as e:
                                logger.warning(
                                    "Failed to backfill memory nodes for %s: %s",
                                    c.id,
                                    e,
                                )
                        else:
                            needs_reconsolidation = True
                            self.conversation_repo.mark_requires_consolidation(c.id, True)
                            logger.info(
                                "Flagged %s for re-consolidation (unparseable old-format checkpoint)",
                                c.id,
                            )

            requires_consolidation = getattr(c, "requires_consolidation", 0)

            if requires_consolidation:
                # Rule 3: Explicit flag — always consolidate, no conditions
                pass
            elif needs_reconsolidation:
                # Old-format backfill — also bypass all checks
                pass
            else:
                # Compute message counts for proactive rules on the active branch
                last_msgs = self.message_repo.get_recent(limit=1, conversation_id=c.id)
                if not last_msgs:
                    continue
                leaf_message = last_msgs[0]
                ancestor_msgs = self.message_repo.get_ancestor_path(leaf_message.id)
                ancestor_ids = [m.id for m in ancestor_msgs if m.id is not None]

                checkpoint = self.checkpoint_repo.get_latest_checkpoint_for_path(c.id, ancestor_ids)
                checkpoint_msg_count = checkpoint["message_count"] if checkpoint else 0
                total_msg_count = len(ancestor_msgs)
                new_msg_count = total_msg_count - checkpoint_msg_count

                if new_msg_count <= 0:
                    continue

                last_time = getattr(c, "last_consolidated_at", None)
                if last_time:
                    # Rule 1: Previously consolidated — consolidate if >cooldown AND ≥N new messages
                    if last_time.tzinfo is None:
                        last_time = last_time.replace(tzinfo=UTC)
                    elapsed = datetime.now(UTC) - last_time
                    if elapsed.total_seconds() < self.consolidate_cooldown_hours * 3600:
                        continue
                    if new_msg_count < self.consolidate_min_new_messages:
                        continue
                else:
                    # Rule 2: Never consolidated — consolidate if ≥N total messages
                    if total_msg_count < self.consolidate_first_time_threshold:
                        continue

            # Perform incremental consolidation
            try:
                await self._consolidate_conversation(c)
            except Exception as e:
                logger.exception("Failed to consolidate conversation %s: %s", c.id, e)

    async def _consolidate_conversation(self, conversation) -> None:
        conversation_id = conversation.id
        memory_node_repo = getattr(self.app_state, "memory_node_repo", None)

        last_msgs = self.message_repo.get_recent(limit=1, conversation_id=conversation_id)
        if not last_msgs:
            return
        leaf_message = last_msgs[0]
        leaf_message_id = leaf_message.id

        ancestor_msgs = self.message_repo.get_ancestor_path(leaf_message_id)
        ancestor_msgs = [m for m in ancestor_msgs if m.quality_status != "degraded"]
        ancestor_ids = [m.id for m in ancestor_msgs if m.id is not None]

        checkpoint = self.checkpoint_repo.get_latest_checkpoint_for_path(conversation_id, ancestor_ids)

        checkpoint_id = checkpoint.get("id") if checkpoint else None
        existing_nodes = (
            memory_node_repo.get_nodes_by_checkpoint(checkpoint_id) if (memory_node_repo and checkpoint_id) else []
        )

        total_msg_count = len(ancestor_msgs)
        is_reconsolidation = bool(checkpoint and not existing_nodes and checkpoint.get("summary"))

        if is_reconsolidation:
            new_messages = ancestor_msgs
            logger.info(
                "Re-consolidating %s from scratch (old-format checkpoint, %d total messages)",
                conversation_id,
                total_msg_count,
            )
        else:
            if checkpoint:
                checkpoint_msg_id = checkpoint.get("message_id")
                if checkpoint_msg_id is not None:
                    idx = -1
                    for i, m in enumerate(ancestor_msgs):
                        if m.id == checkpoint_msg_id:
                            idx = i
                            break
                    if idx != -1:
                        new_messages = ancestor_msgs[idx + 1 :]
                    else:
                        checkpoint_msg_count = checkpoint.get("message_count", 0)
                        new_messages = ancestor_msgs[checkpoint_msg_count:]
                else:
                    checkpoint_msg_count = checkpoint.get("message_count", 0)
                    new_messages = ancestor_msgs[checkpoint_msg_count:]
            else:
                new_messages = ancestor_msgs

        if not new_messages:
            self.conversation_repo.mark_requires_consolidation(conversation_id, False)
            self.conversation_repo.update_last_consolidated_at(conversation_id)
            logger.info(
                "No new messages since last checkpoint for %s, cleared requires_consolidation flag.",
                conversation_id,
            )
            return

        # Check if conversation is a dream thread and whether its recent trace is inert
        is_dream = False
        if hasattr(self.conversation_repo, "get_tags"):
            tags = self.conversation_repo.get_tags(conversation_id)
            is_dream = any(t.get("tag_type") == "structural" and t.get("tag") == "dreams" for t in tags)

        closure_repo = getattr(self, "dream_closure_repo", None) or getattr(self.app_state, "dream_closure_repo", None)
        if is_dream and closure_repo and hasattr(closure_repo, "get_recent_traces"):
            recent_traces = closure_repo.get_recent_traces(conversation_id=conversation_id, limit=2)
            if recent_traces and all(
                tr.get("metabolic_state") == "inert" or tr.get("abstention") for tr in recent_traces
            ):
                self.conversation_repo.mark_requires_consolidation(conversation_id, False)
                self.conversation_repo.update_last_consolidated_at(conversation_id)
                logger.info(
                    "Skipping memory/belief writeback for inert dream conversation %s",
                    conversation_id,
                )
                return

        # Format new messages text
        prompt_label = "Dream Prompt" if is_dream else "Human"
        formatted_lines = []
        for msg in new_messages:
            speaker_label = prompt_label if msg.speaker == "human" else "Agent"
            formatted_lines.append(f"{speaker_label}: {msg.content}")
        new_messages_text = "\n".join(formatted_lines)

        # Build prompt
        if existing_nodes:
            compact_summary = build_compact_node_summary(existing_nodes)
            prompt_text = (
                "We are incrementally updating the intra-active memory nodes from a conversation.\n\n"
                "Existing Memory Nodes (preserve unchanged ones by not including them in output):\n"
                f'"""\n{compact_summary}\n"""\n\n'
                "New Messages to integrate:\n"
                f'"""\n{new_messages_text}\n"""\n\n'
                "Return ONLY new nodes and nodes whose stance, intensity, or shape has shifted due to the new messages. "
                "Use existing node IDs for modifications. Omit nodes that are unchanged."
            )
        else:
            prompt_text = f'Perform sedimentation on this conversation encounter.\n\n"""\n{new_messages_text}\n"""\n'

        bg_engine = getattr(self.app_state, "background_engine", None)
        if not bg_engine:
            logger.warning("No background engine available for consolidation")
            return

        # ── Call 1: Memory nodes (YAML) ──
        logger.info(
            "Running node consolidation for conversation %s (messages count along branch: %d)",
            conversation_id,
            total_msg_count,
        )
        node_result = await bg_engine.run("consolidate", {"text": prompt_text})

        raw_output = node_result.get("content", "").strip()
        model_used = node_result.get("model", "")

        if not raw_output:
            logger.warning("Empty consolidation result for %s", conversation_id)
            self.conversation_repo.mark_requires_consolidation(conversation_id, False)
            self.conversation_repo.update_last_consolidated_at(conversation_id)
            return

        # ── Call 2: Human-readable summary (prose) ──
        human_summary = await generate_human_summary_text(bg_engine, new_messages)
        if human_summary:
            logger.info("Generated human summary for %s (%d chars)", conversation_id, len(human_summary))
        else:
            logger.warning("Empty summary result for %s", conversation_id)

        # Save checkpoint with both raw nodes output and human summary
        checkpoint_id = self.checkpoint_repo.save(
            conversation_id,
            total_msg_count,
            raw_output,
            model_used,
            human_summary=human_summary,
            message_id=leaf_message_id,
        )
        logger.info("Consolidation checkpoint saved for %s (%d msgs)", conversation_id, total_msg_count)

        # Parse structured nodes
        parsed_nodes, parse_tier = parse_sedimentation_yaml(raw_output)

        # Merge with existing nodes
        merged_nodes = merge_nodes(existing_nodes, parsed_nodes)

        # Store structured nodes
        if memory_node_repo and merged_nodes:
            try:
                memory_node_repo.delete_by_checkpoint(checkpoint_id)
                memory_node_repo.save_nodes(conversation_id, checkpoint_id, merged_nodes)
            except Exception as e:
                logger.exception("Failed to save memory nodes for %s: %s", conversation_id, e)

        # ── Belief System Write-Back Pass ──
        # Synchronize memory node scars, tensions, and intensity shifts into persistent belief nodes
        if self.belief_repo and merged_nodes:
            try:
                self._integrate_consolidated_beliefs(conversation_id, merged_nodes)
            except Exception as e:
                logger.warning("Failed to integrate consolidated beliefs for %s: %s", conversation_id, e)

        # Diffractive keys from merged nodes (replace old keyword tags)
        self._sync_diffractive_tags(conversation_id, merged_nodes)

        # Clear flag and update timestamp
        self.conversation_repo.mark_requires_consolidation(conversation_id, False)
        self.conversation_repo.update_last_consolidated_at(conversation_id)

        logger.info(
            "Consolidated %s: %d nodes (tier %d, %d chars raw output)",
            conversation_id,
            len(merged_nodes),
            parse_tier,
            len(raw_output),
        )

    def _sync_diffractive_tags(self, conversation_id: str, nodes: list[dict]) -> None:
        """Remove old keyword/diffractive tags and re-add from merged nodes."""
        seen_keys = set()
        for node in nodes:
            dk = node.get("diffractive_key", "").strip()
            if dk:
                seen_keys.add(dk)

        try:
            self.conversation_repo.sync_diffractive_tags(conversation_id, list(seen_keys))
            if seen_keys:
                logger.info(
                    "Synced %d diffractive keys for conversation %s",
                    len(seen_keys),
                    conversation_id,
                )
        except Exception as e:
            logger.warning("Failed to sync diffractive tags for %s: %s", conversation_id, e)

    def _integrate_consolidated_beliefs(self, conversation_id: str, nodes: list[dict]) -> None:
        """Write back memory node insights, scars, and intensity shifts into belief_nodes & belief_events."""
        if not self.belief_repo:
            return

        active_beliefs = self.belief_repo.list_beliefs("symbia")
        if not active_beliefs:
            return

        updated_count = 0
        for node in nodes:
            key = (node.get("diffractive_key") or "").strip().lower()
            scar_text = node.get("scar", "").strip()
            node_type = node.get("type", "").lower()
            intensity = float(node.get("intensity", 0.5))

            # Match against active beliefs by label, diffractive_key, or statement substring
            matched_belief = None
            for b in active_beliefs:
                b_label = b.label.lower()
                if key and (key in b_label or b_label in key):
                    matched_belief = b
                    break
                if key and (key in b.statement.lower()):
                    matched_belief = b
                    break

            if matched_belief:
                # Calculate confidence adjust based on memory node intensity and type
                # Scars/tensions reduce confidence slightly (introducing productive friction), concepts/patterns reinforce
                delta_conf = 0.0
                if node_type == "scar":
                    delta_conf = -0.05 * (1.0 - intensity)
                elif node_type == "tension":
                    delta_conf = -0.08 * intensity
                elif node_type == "concept":
                    delta_conf = 0.05 * intensity

                new_confidence = max(0.01, min(1.0, matched_belief.confidence + delta_conf))

                # Update belief in DB if confidence changed or scar present
                if abs(new_confidence - matched_belief.confidence) > 0.001 or scar_text:
                    self.belief_repo.update_belief(
                        belief_id=matched_belief.id,
                        confidence=new_confidence,
                        vector_16d=matched_belief.vector_16d,
                        origin=matched_belief.origin,
                        lifecycle_stage=matched_belief.lifecycle_stage,
                        suppress_stage_notification=True,
                    )

                    # Record a belief event to leave a permanent trace in belief_events table
                    import uuid

                    rationale = (
                        f"Consolidation pass for {conversation_id} (type={node_type}, intensity={intensity:.2f})"
                    )
                    if scar_text:
                        rationale += f" [Scar: {scar_text[:100]}]"

                    self.belief_repo.insert_belief_event(
                        event_id=str(uuid.uuid4()),
                        belief_id=matched_belief.id,
                        source_type="dream_consolidation",
                        source_id=conversation_id,
                        alignment=1.0 if delta_conf >= 0 else -1.0,
                        perturbation=abs(delta_conf),
                        event_type="consolidation_suture",
                        impact=delta_conf,
                        rationale=rationale,
                        suppress_notification=False,
                    )
                    updated_count += 1

        if updated_count > 0:
            logger.info(
                "Integrated %d belief updates from conversation %s consolidation", updated_count, conversation_id
            )
