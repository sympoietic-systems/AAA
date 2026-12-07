"""Schema tables for dream topic closures, metabolic traces, and seed usage history."""

import sqlite3


def up(conn: sqlite3.Connection) -> None:
    conn.execute(
        """CREATE TABLE IF NOT EXISTS dream_topic_closures (
            conversation_id TEXT PRIMARY KEY,
            title TEXT NOT NULL,
            closed_at TEXT NOT NULL,
            closure_reason TEXT NOT NULL,
            turns_executed INTEGER NOT NULL DEFAULT 0,
            abstention INTEGER NOT NULL DEFAULT 0,
            traversed_json TEXT NOT NULL DEFAULT '[]',
            unresolved_friction_json TEXT NOT NULL DEFAULT '[]',
            centroid_embedding BLOB,
            embedding_dim INTEGER DEFAULT 0,
            cooldown_until TEXT
        )"""
    )
    conn.execute(
        """CREATE TABLE IF NOT EXISTS dream_metabolic_trace (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            dream_log_id INTEGER,
            conversation_id TEXT NOT NULL,
            prompt_msg_id INTEGER,
            response_msg_id INTEGER,
            action TEXT NOT NULL,
            novelty_score REAL,
            frame_sig_json TEXT NOT NULL DEFAULT '{}',
            metabolic_state TEXT NOT NULL,
            abstention INTEGER NOT NULL DEFAULT 0,
            created_at TEXT NOT NULL
        )"""
    )
    conn.execute(
        """CREATE INDEX IF NOT EXISTS idx_dream_metabolic_trace_conv
           ON dream_metabolic_trace (conversation_id, created_at DESC)"""
    )
    conn.execute(
        """CREATE TABLE IF NOT EXISTS dream_seed_history (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            source_type TEXT NOT NULL,
            source_id TEXT NOT NULL,
            action TEXT NOT NULL,
            conversation_id TEXT NOT NULL,
            used_at TEXT NOT NULL
        )"""
    )
    conn.execute(
        """CREATE INDEX IF NOT EXISTS idx_dream_seed_history_lookup
           ON dream_seed_history (source_type, source_id, used_at DESC)"""
    )
