"""Tests for dream exploration ecology, novelty gating, topic closure, and daily summary attribution."""

from __future__ import annotations

import asyncio
from pathlib import Path
from types import SimpleNamespace

import numpy as np
import yaml

from backend.metabolisation.daemon import AutopoieticDreamDaemon
from backend.metabolisation.dream_novelty import (
    compute_centroid,
    compute_thread_internal_drift,
    evaluate_prompt_novelty,
    is_query_diverse,
)
from backend.storage.database import init_db
from backend.storage.repositories.cognitive.dream_closure import DreamClosureRepository
from backend.storage.repositories.cognitive.dream_log import DreamLogRepository
from backend.storage.repositories.conversation.conversation import ConversationRepository
from backend.storage.repositories.conversation.message import MessageRepository
from backend.storage.repositories.telemetry.daily_summary_repository import DailySummaryRepository
from backend.storage.repositories.telemetry.perception_sediment import PerceptionSedimentRepository


class _NoDuplicateKeyLoader(yaml.SafeLoader):
    pass


def _construct_mapping_no_duplicates(loader: yaml.SafeLoader, node: yaml.MappingNode, deep: bool = False):
    mapping = {}
    for key_node, value_node in node.value:
        key = loader.construct_object(key_node, deep=deep)
        if key in mapping:
            raise AssertionError(f"Duplicate YAML key detected: {key!r}")
        mapping[key] = loader.construct_object(value_node, deep=deep)
    return mapping


_NoDuplicateKeyLoader.add_constructor(
    yaml.resolver.BaseResolver.DEFAULT_MAPPING_TAG,
    _construct_mapping_no_duplicates,
)


def _unit_vec(seed: int, dim: int = 16) -> np.ndarray:
    rng = np.random.default_rng(seed)
    vec = rng.standard_normal(dim).astype(np.float32)
    return (vec / np.linalg.norm(vec)).astype(np.float32)


def test_config_yaml_has_no_duplicate_keys():
    cfg_path = Path(__file__).resolve().parents[3] / "backend" / "config.yaml"
    data = yaml.load(cfg_path.read_text(encoding="utf-8"), Loader=_NoDuplicateKeyLoader)
    assert data["daemon"]["dream_convo_hard_cap"] == 12
    assert data["daemon"]["dream_convo_soft_cap"] == 8
    assert data["daemon"]["belief_dream_cooldown_minutes"] >= 1440


def test_non_dream_seed_sampling_excludes_dreams(tmp_path: Path):
    db_path = str(tmp_path / "test_seeds.db")
    init_db(db_path).close()
    conv_repo = ConversationRepository(db_path)
    msg_repo = MessageRepository(db_path)

    conv_repo.create("human_1", agent_id="symbia", title="Human Topic")
    conv_repo.create("dream_1", agent_id="symbia", title="Dream Loop")
    conv_repo.add_tag("dream_1", "dreams", "structural")

    emb = _unit_vec(1, 384)
    sig = _unit_vec(2, 16)
    msg_repo.insert(
        speaker="human",
        content="Concrete technical question about memory",
        embedding=emb.tobytes(),
        embedding_model="test",
        embedding_dim=384,
        structural_signature=sig.tobytes(),
        conversation_id="human_1",
    )
    msg_repo.insert(
        speaker="apparatus",
        content="Looped dream reply about scar fold",
        embedding=emb.tobytes(),
        embedding_model="test",
        embedding_dim=384,
        structural_signature=sig.tobytes(),
        conversation_id="dream_1",
    )

    non_dream = msg_repo.get_non_dream_embeddings_and_signatures("other_convo", limit=50)
    assert len(non_dream) == 1
    assert non_dream[0][3] == "human_1"


def test_resolve_dream_conversation_fixes_dict_diversity_and_excludes_closed(tmp_path: Path):
    db_path = str(tmp_path / "test_diversity.db")
    init_db(db_path).close()
    conv_repo = ConversationRepository(db_path)
    msg_repo = MessageRepository(db_path)
    dream_log_repo = DreamLogRepository(db_path)

    conv_repo.create("d_open", agent_id="symbia", title="Open Basin")
    conv_repo.add_tag("d_open", "dreams", "structural")
    conv_repo.create("d_closed", agent_id="symbia", title="Closed Basin")
    conv_repo.add_tag("d_closed", "dreams", "structural")
    conv_repo.add_tag("d_closed", "dream:closed", "structural")

    m1 = msg_repo.insert(
        speaker="human",
        content="p1",
        embedding=b"",
        embedding_model="test",
        embedding_dim=0,
        conversation_id="d_open",
    )
    m2 = msg_repo.insert(
        speaker="apparatus",
        content="r1",
        embedding=b"",
        embedding_model="test",
        embedding_dim=0,
        conversation_id="d_open",
    )
    dream_log_repo.log_dream("d_open", "nomadic_synthesis", m1.id, m2.id)
    dream_log_repo.log_dream("d_open", "nomadic_synthesis", m1.id, m2.id)

    state = SimpleNamespace(
        config={"daemon": {"dream_convo_diversity_window": 4, "dream_convo_max_recent_repeats": 2}},
        message_repo=msg_repo,
        belief_repo=SimpleNamespace(list_beliefs=lambda _: []),
        conversation_repo=conv_repo,
        dream_log_repo=dream_log_repo,
        dream_closure_repo=DreamClosureRepository(db_path),
        pipeline=None,
        background_engine=None,
        llm_provider=None,
    )
    daemon = AutopoieticDreamDaemon(state)

    # Both d_open (repeated >=2 in window) and d_closed (tagged dream:closed) are excluded -> creates new basin
    resolved = asyncio.run(daemon._resolve_dream_conversation("nomadic_synthesis", "New unrelated topic", "New Basin"))
    assert resolved not in ("d_open", "d_closed")


def test_stagnation_cursor_and_action_rotation(tmp_path: Path):
    db_path = str(tmp_path / "test_rotation.db")
    init_db(db_path).close()
    conv_repo = ConversationRepository(db_path)
    msg_repo = MessageRepository(db_path)
    dream_log_repo = DreamLogRepository(db_path)
    sediment_repo = PerceptionSedimentRepository(db_path)

    conv_repo.create("active_1", agent_id="symbia", title="Idle Human Chat")
    p = msg_repo.insert(
        speaker="human",
        content="Hello",
        embedding=b"",
        embedding_model="test",
        embedding_dim=0,
        conversation_id="active_1",
    )
    r = msg_repo.insert(
        speaker="apparatus",
        content="Reply",
        embedding=b"",
        embedding_model="test",
        embedding_dim=0,
        conversation_id="active_1",
    )
    dream_log_repo.log_dream("d1", "nomadic_synthesis", p.id, r.id)

    state = SimpleNamespace(
        config={"daemon": {"stagnation_action_cooldown_hours": 24}},
        message_repo=msg_repo,
        belief_repo=SimpleNamespace(list_beliefs=lambda _: []),
        conversation_repo=conv_repo,
        perception_repo=sediment_repo,
        dream_log_repo=dream_log_repo,
        dream_closure_repo=DreamClosureRepository(db_path),
        pipeline=None,
        registry={},
    )
    daemon = AutopoieticDreamDaemon(state)
    daemon._mark_stagnation_handled("active_1")

    ranked = daemon._score_candidate_actions("active_1", stagnant=True, hotspot=None, score=0.0)
    assert ranked[0] == "sediment_diffraction"
    assert ranked.index("nomadic_synthesis") > 0


def test_frame_novelty_gate_rejects_paraphrase_and_closed_centroid():
    v_base = _unit_vec(10, 16)
    v_near = v_base.copy()
    v_other = _unit_vec(99, 16)

    recent = [{"content": "Silence and scar fold in the unchosen grammar path", "embedding": v_other}]
    closed = [{"title": "the-scar-fold-not", "centroid_vector": v_base}]

    res_closed = evaluate_prompt_novelty(
        "Completely new words but same closed basin",
        v_near,
        recent,
        closed,
    )
    assert res_closed["passed"] is False
    assert res_closed["reason"] == "closed_topic_repulsion"

    v_lexical = _unit_vec(77, 16)
    res_lexical = evaluate_prompt_novelty(
        "Silence and scar fold in the unchosen grammar path today",
        v_lexical,
        recent,
        [],
    )
    assert res_lexical["passed"] is False
    assert res_lexical["reason"] == "lexical_frame_overlap"


def test_thread_internal_drift_and_query_diversity():
    vecs = [_unit_vec(1, 16), _unit_vec(1, 16), _unit_vec(1, 16), _unit_vec(1, 16)]
    drift = compute_thread_internal_drift(vecs, window=3)
    assert drift is not None
    assert drift < 0.01

    blob, dim = compute_centroid(vecs)
    assert blob is not None and dim == 16

    recent_q = [{"query_used": "current research attractor-anti-flattening"}]
    assert is_query_diverse("attractor anti flattening current research", recent_q) is False
    assert is_query_diverse("predictive coding active inference falsification", recent_q) is True


def test_daily_summary_distinguishes_dreams_from_human(tmp_path: Path):
    db_path = str(tmp_path / "test_daily.db")
    init_db(db_path).close()
    conv_repo = ConversationRepository(db_path)
    msg_repo = MessageRepository(db_path)
    closure_repo = DreamClosureRepository(db_path)
    daily_repo = DailySummaryRepository(db_path)

    from datetime import UTC, datetime

    today = datetime.now(UTC).strftime("%Y-%m-%d")
    conv_repo.create("d1", agent_id="symbia", title="the-scar-fold-not")
    conv_repo.add_tag("d1", "dreams", "structural")
    conv_repo.add_tag("d1", "dream:closed", "structural")
    msg_repo.insert(
        speaker="human",
        content="Synthetic dream prompt",
        embedding=b"",
        embedding_model="test",
        embedding_dim=0,
        conversation_id="d1",
    )
    msg_repo.insert(
        speaker="apparatus",
        content="Dream reflection",
        embedding=b"",
        embedding_model="test",
        embedding_dim=0,
        conversation_id="d1",
    )

    closure_repo.record_closure(
        conversation_id="d1",
        title="the-scar-fold-not",
        closure_reason="metabolic_saturation",
        turns_executed=6,
        abstention=True,
        traversed=["msg:1"],
        unresolved_friction=["No new ground"],
        closed_at=f"{today}T10:02:00+00:00",
    )

    transcripts = daily_repo.get_daily_transcripts(today)
    joined = "\n".join(transcripts)
    assert "Autonomous Dream (closed): the-scar-fold-not" in joined
    assert "DREAM PROMPT: Synthetic dream prompt" in joined
    assert "HUMAN:" not in joined

    details = daily_repo.get_daily_details(today)
    assert details["conversations"][0]["is_dream"] is True
    assert details["conversations"][0]["is_closed"] is True
    assert details["metabolic_health"]["abstention_closures"] == 1
