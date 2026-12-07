"""Dry-run-by-default utility to close open looping dream threads and seed repulsion centroids.

Usage:
    uv run python scripts/close_looping_dreams.py --db-path backend/data/aaa.db
    uv run python scripts/close_looping_dreams.py --db-path backend/data/aaa.db --apply
"""

from __future__ import annotations

import argparse
from datetime import UTC, datetime, timedelta
from pathlib import Path

from backend.metabolisation.dream_novelty import compute_centroid
from backend.storage.database import init_db
from backend.storage.repositories.cognitive.dream_closure import DreamClosureRepository
from backend.storage.repositories.conversation.conversation import ConversationRepository
from backend.storage.repositories.conversation.message import MessageRepository


def run_cleanup(db_path: str, *, apply: bool = False, cooldown_days: int = 30) -> list[dict[str, object]]:
    """Inspect open dream conversations and optionally mark them dream:closed with centroids."""
    init_db(db_path).close()
    conv_repo = ConversationRepository(db_path)
    msg_repo = MessageRepository(db_path)
    closure_repo = DreamClosureRepository(db_path)

    results: list[dict[str, object]] = []
    cooldown_until = (datetime.now(UTC) + timedelta(days=cooldown_days)).isoformat()

    for convo in conv_repo.list_all():
        tags = conv_repo.get_tags(convo.id)
        is_dream = any(t["tag_type"] == "structural" and t["tag"] == "dreams" for t in tags)
        is_closed = any(t["tag_type"] == "structural" and t["tag"] == "dream:closed" for t in tags)
        if not is_dream or is_closed:
            continue

        msg_count = msg_repo.count_messages(convo.id)
        embs = msg_repo.get_embeddings_by_speaker("human", limit=24, conversation_id=convo.id)
        centroid_blob, emb_dim = compute_centroid(embs)

        entry: dict[str, object] = {
            "conversation_id": convo.id,
            "title": convo.title,
            "message_count": msg_count,
            "has_centroid": centroid_blob is not None,
            "applied": apply,
        }
        results.append(entry)

        if apply:
            conv_repo.add_tag(convo.id, "dream:closed", "structural")
            closure_repo.record_closure(
                conversation_id=convo.id,
                title=convo.title or convo.id,
                closure_reason="manual_cleanup",
                turns_executed=max(1, msg_count // 2),
                abstention=True,
                traversed=[],
                unresolved_friction=["Closed during post-loop cleanup to seed closed-topic repulsion."],
                centroid_embedding=centroid_blob,
                embedding_dim=emb_dim,
                cooldown_until=cooldown_until,
            )

    return results


def main() -> None:
    parser = argparse.ArgumentParser(description="Close open looping dream threads (dry-run by default).")
    parser.add_argument("--db-path", default="backend/data/aaa.db", help="Path to SQLite database.")
    parser.add_argument("--apply", action="store_true", help="Persist dream:closed tags and centroids.")
    parser.add_argument("--cooldown-days", type=int, default=30, help="Repulsion cooldown in days.")
    args = parser.parse_args()

    db = Path(args.db_path)
    if not db.exists():
        raise SystemExit(f"Database not found: {db}")

    rows = run_cleanup(str(db), apply=args.apply, cooldown_days=args.cooldown_days)
    mode = "APPLIED" if args.apply else "DRY-RUN"
    print(f"[{mode}] Open dream threads found: {len(rows)}")
    for item in rows:
        print(
            f"  {item['conversation_id']} | msgs={item['message_count']} | "
            f"centroid={item['has_centroid']} | {item['title']}"
        )


if __name__ == "__main__":
    main()
