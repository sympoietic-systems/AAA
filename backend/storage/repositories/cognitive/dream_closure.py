"""Persistence for dream topic closures, metabolic traces, and seed history."""

from __future__ import annotations

import json
from datetime import UTC, datetime
from typing import Any

import numpy as np

from backend.storage.connection import with_connection
from backend.storage.repositories.base import BaseRepository


class DreamClosureRepository(BaseRepository):
    """Repository managing dream_topic_closures, dream_metabolic_trace, and dream_seed_history."""

    @with_connection
    def record_closure(
        self,
        *,
        conversation_id: str,
        title: str,
        closure_reason: str,
        turns_executed: int,
        abstention: bool,
        traversed: list[Any],
        unresolved_friction: list[Any],
        centroid_embedding: bytes | None = None,
        embedding_dim: int = 0,
        cooldown_until: str | None = None,
        closed_at: str | None = None,
    ) -> None:
        conn = self._conn()
        ts = closed_at or datetime.now(UTC).isoformat()
        conn.execute(
            """INSERT INTO dream_topic_closures
               (conversation_id, title, closed_at, closure_reason, turns_executed, abstention,
                traversed_json, unresolved_friction_json, centroid_embedding, embedding_dim, cooldown_until)
               VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
               ON CONFLICT(conversation_id) DO UPDATE SET
                   title = excluded.title,
                   closed_at = excluded.closed_at,
                   closure_reason = excluded.closure_reason,
                   turns_executed = excluded.turns_executed,
                   abstention = excluded.abstention,
                   traversed_json = excluded.traversed_json,
                   unresolved_friction_json = excluded.unresolved_friction_json,
                   centroid_embedding = excluded.centroid_embedding,
                   embedding_dim = excluded.embedding_dim,
                   cooldown_until = excluded.cooldown_until""",
            (
                conversation_id,
                title,
                ts,
                closure_reason,
                turns_executed,
                1 if abstention else 0,
                json.dumps(traversed, ensure_ascii=False),
                json.dumps(unresolved_friction, ensure_ascii=False),
                centroid_embedding,
                embedding_dim,
                cooldown_until,
            ),
        )
        conn.commit()

    @with_connection
    def get_closure(self, conversation_id: str) -> dict[str, Any] | None:
        conn = self._conn()
        row = conn.execute(
            "SELECT * FROM dream_topic_closures WHERE conversation_id = ?",
            (conversation_id,),
        ).fetchone()
        return self._decode_closure_row(row) if row else None

    @with_connection
    def list_active_closures(self, now_iso: str | None = None, limit: int = 100) -> list[dict[str, Any]]:
        conn = self._conn()
        cutoff = now_iso or datetime.now(UTC).isoformat()
        rows = conn.execute(
            """SELECT * FROM dream_topic_closures
               WHERE cooldown_until IS NULL OR cooldown_until > ?
               ORDER BY closed_at DESC
               LIMIT ?""",
            (cutoff, limit),
        ).fetchall()
        return [self._decode_closure_row(r) for r in rows]

    @with_connection
    def list_closed_between(self, start_iso: str, end_iso: str) -> list[dict[str, Any]]:
        conn = self._conn()
        rows = conn.execute(
            """SELECT * FROM dream_topic_closures
               WHERE closed_at >= ? AND closed_at < ?
               ORDER BY closed_at DESC""",
            (start_iso, end_iso),
        ).fetchall()
        return [self._decode_closure_row(r) for r in rows]

    @with_connection
    def record_metabolic_trace(
        self,
        *,
        conversation_id: str,
        action: str,
        metabolic_state: str,
        abstention: bool = False,
        novelty_score: float | None = None,
        frame_sig: dict[str, Any] | None = None,
        dream_log_id: int | None = None,
        prompt_msg_id: int | None = None,
        response_msg_id: int | None = None,
        created_at: str | None = None,
    ) -> int:
        conn = self._conn()
        ts = created_at or datetime.now(UTC).isoformat()
        cursor = conn.execute(
            """INSERT INTO dream_metabolic_trace
               (dream_log_id, conversation_id, prompt_msg_id, response_msg_id, action,
                novelty_score, frame_sig_json, metabolic_state, abstention, created_at)
               VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
            (
                dream_log_id,
                conversation_id,
                prompt_msg_id,
                response_msg_id,
                action,
                novelty_score,
                json.dumps(frame_sig or {}, ensure_ascii=False),
                metabolic_state,
                1 if abstention else 0,
                ts,
            ),
        )
        conn.commit()
        return int(cursor.lastrowid or 0)

    @with_connection
    def get_recent_traces(self, conversation_id: str | None = None, limit: int = 30) -> list[dict[str, Any]]:
        conn = self._conn()
        if conversation_id:
            rows = conn.execute(
                """SELECT * FROM dream_metabolic_trace
                   WHERE conversation_id = ?
                   ORDER BY id DESC LIMIT ?""",
                (conversation_id, limit),
            ).fetchall()
        else:
            rows = conn.execute(
                "SELECT * FROM dream_metabolic_trace ORDER BY id DESC LIMIT ?",
                (limit,),
            ).fetchall()
        result: list[dict[str, Any]] = []
        for row in rows:
            item = dict(row)
            item["abstention"] = bool(item.get("abstention"))
            try:
                item["frame_sig"] = json.loads(item.get("frame_sig_json") or "{}")
            except ValueError:
                item["frame_sig"] = {}
            result.append(item)
        return result

    @with_connection
    def record_seed_usage(
        self,
        *,
        source_type: str,
        source_id: str,
        action: str,
        conversation_id: str,
        used_at: str | None = None,
    ) -> int:
        conn = self._conn()
        ts = used_at or datetime.now(UTC).isoformat()
        cursor = conn.execute(
            """INSERT INTO dream_seed_history
               (source_type, source_id, action, conversation_id, used_at)
               VALUES (?, ?, ?, ?, ?)""",
            (source_type, source_id, action, conversation_id, ts),
        )
        conn.commit()
        return int(cursor.lastrowid or 0)

    @with_connection
    def get_recent_seed_ids(self, source_type: str | None = None, limit: int = 50) -> list[dict[str, Any]]:
        conn = self._conn()
        if source_type:
            rows = conn.execute(
                """SELECT source_type, source_id, action, conversation_id, used_at
                   FROM dream_seed_history
                   WHERE source_type = ?
                   ORDER BY id DESC LIMIT ?""",
                (source_type, limit),
            ).fetchall()
        else:
            rows = conn.execute(
                """SELECT source_type, source_id, action, conversation_id, used_at
                   FROM dream_seed_history
                   ORDER BY id DESC LIMIT ?""",
                (limit,),
            ).fetchall()
        return [dict(r) for r in rows]

    @with_connection
    def get_seed_usage_counts(self, source_type: str) -> dict[str, int]:
        conn = self._conn()
        rows = conn.execute(
            """SELECT source_id, COUNT(*) AS cnt
               FROM dream_seed_history
               WHERE source_type = ?
               GROUP BY source_id""",
            (source_type,),
        ).fetchall()
        return {str(r["source_id"]): int(r["cnt"]) for r in rows}

    @staticmethod
    def _decode_closure_row(row: Any) -> dict[str, Any]:
        item = dict(row)
        item["abstention"] = bool(item.get("abstention"))
        for src_key, dst_key in (
            ("traversed_json", "traversed"),
            ("unresolved_friction_json", "unresolved_friction"),
        ):
            try:
                item[dst_key] = json.loads(item.get(src_key) or "[]")
            except ValueError:
                item[dst_key] = []
        blob = item.get("centroid_embedding")
        dim = int(item.get("embedding_dim") or 0)
        if isinstance(blob, (bytes, bytearray)) and dim > 0:
            vec = np.frombuffer(blob, dtype="float32")
            item["centroid_vector"] = vec if len(vec) == dim else None
        else:
            item["centroid_vector"] = None
        return item
