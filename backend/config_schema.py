"""Declarative environment-variable override schema.

Provides an EnvOverride dataclass so all AAA_* env-var overrides are
defined in one place rather than scattered through config.py.

Usage in config.py:
    from backend.config_schema import ENV_OVERRIDES
    for ov in ENV_OVERRIDES:
        ov.apply(config)
"""

import os
from collections.abc import Callable
from dataclasses import dataclass
from typing import Any


@dataclass
class EnvOverride:
    """Describes how an environment variable overrides a config key.

    Args:
        env_var:   The environment variable name (e.g. "AAA_LLM_MODEL").
        section:   The top-level config section (e.g. "llm").
        key:       The key within that section (e.g. "model").
        parser:    Callable to transform the string value. Default: str.
        default:   Fallback behaviour description (unused at runtime; documentation only).
    """

    env_var: str
    section: str
    key: str
    parser: Callable[[str], Any] = str
    sub_key: str = ""  # Optional nested key: config[section][key][sub_key]

    def apply(self, config: dict) -> None:
        """Read env_var and, if set, write parsed value into config[section][key][sub_key]."""
        raw = os.environ.get(self.env_var)
        if raw is None:
            return
        try:
            if self.sub_key:
                cfg = config.setdefault(self.section, {}).setdefault(self.key, {})
                cfg[self.sub_key] = self.parser(raw)
            else:
                config.setdefault(self.section, {})[self.key] = self.parser(raw)
        except (ValueError, TypeError):
            pass  # Malformed env value → skip (keep config-file default)


# ── Parser helpers ─────────────────────────────────────────────────────


def _parse_bool(v: str) -> bool:
    return v.lower() in ("true", "1", "yes")


def _parse_int(v: str) -> int:
    return int(v)


def _parse_float(v: str) -> float:
    return float(v)


def _parse_list(v: str) -> list[str]:
    return [m.strip() for m in v.split(",") if m.strip()]


def _parse_json_dict(v: str) -> dict:
    import json

    if not v or not v.strip():
        return {}
    try:
        data = json.loads(v)
        return data if isinstance(data, dict) else {}
    except Exception:
        return {}


# ── All environment-variable overrides ─────────────────────────────────

ENV_OVERRIDES: list[EnvOverride] = [
    # ── Core ──
    EnvOverride("AAA_LLM_MODELS", "llm", "models", _parse_list),
    EnvOverride("AAA_LLM_FALLBACK_MODEL", "llm", "fallback_model"),
    EnvOverride("AAA_LLM_PROVIDER", "llm", "provider"),
    EnvOverride("AAA_LLM_API_BASE", "llm", "api_base"),
    EnvOverride("AAA_LLM_TIMEOUT", "llm", "timeout", _parse_float),
    # ── OpenRouter Provider Routing ──
    EnvOverride("AAA_OPENROUTER_PROVIDER_ORDER", "llm", "openrouter_provider", sub_key="order", parser=_parse_list),
    EnvOverride(
        "AAA_OPENROUTER_ALLOW_FALLBACKS", "llm", "openrouter_provider", sub_key="allow_fallbacks", parser=_parse_bool
    ),
    EnvOverride("AAA_OPENROUTER_PROVIDER_IGNORE", "llm", "openrouter_provider", sub_key="ignore", parser=_parse_list),
    EnvOverride("AAA_OPENROUTER_PROVIDER_ONLY", "llm", "openrouter_provider", sub_key="only", parser=_parse_list),
    EnvOverride("AAA_OPENROUTER_PROVIDERS_MAP", "llm", "openrouter_providers_map", parser=_parse_json_dict),
    EnvOverride("AAA_DB_PATH", "database", "path"),
    EnvOverride("AAA_IDENTITY_PATH", "personality", "path"),
    EnvOverride("AAA_SERVER_HOST", "server", "host"),
    EnvOverride("AAA_SERVER_PORT", "server", "port", _parse_int),
    # ── Embedding ──
    EnvOverride("AAA_EMBEDDING_MODEL", "embedding", "model"),
    EnvOverride("AAA_EMBEDDING_DEVICE", "embedding", "device"),
    EnvOverride("AAA_EMBEDDING_CACHE_DIR", "embedding", "cache_dir"),
    EnvOverride("AAA_EMBEDDING_OFFLINE", "embedding", "offline", _parse_bool),
    # ── Background LLM ──
    EnvOverride("AAA_BACKGROUND_MODEL", "background_llm", "model"),
    EnvOverride("AAA_BACKGROUND_MODELS", "background_llm", "models", _parse_list),
    EnvOverride("AAA_BACKGROUND_API_BASE", "background_llm", "api_base"),
    EnvOverride("AAA_BACKGROUND_FALLBACK_MODEL", "background_llm", "fallback_model"),
    EnvOverride("AAA_BACKGROUND_THINKING", "background_llm", "thinking", lambda v: {"enabled": _parse_bool(v)}),
    # ── Structural LLM ──
    EnvOverride("AAA_STRUCTURAL_MODEL", "structural_llm", "model"),
    EnvOverride("AAA_STRUCTURAL_MODELS", "structural_llm", "models", _parse_list),
    EnvOverride("AAA_STRUCTURAL_API_BASE", "structural_llm", "api_base"),
    EnvOverride("AAA_STRUCTURAL_FALLBACK_MODEL", "structural_llm", "fallback_model"),
    EnvOverride("AAA_STRUCTURAL_THINKING", "structural_llm", "thinking", lambda v: {"enabled": _parse_bool(v)}),
    # ── Vision LLM ──
    EnvOverride("AAA_VISION_MODELS", "vision_llm", "models", _parse_list),
    EnvOverride("AAA_VISION_API_BASE", "vision_llm", "api_base"),
    EnvOverride("AAA_VISION_FALLBACK_MODEL", "vision_llm", "fallback_model"),
    # ── Context ──
    EnvOverride("AAA_CONTEXT_MAX_TOKENS", "context", "max_tokens", _parse_int),
    EnvOverride("AAA_CONTEXT_FLOATING_WINDOW", "context", "floating_window", _parse_int),
    EnvOverride("AAA_CONTEXT_CAVEMAN", "context", "caveman_enabled", _parse_bool),
    EnvOverride("AAA_CONTEXT_CONSOLIDATE_THRESHOLD", "context", "consolidate_threshold", _parse_int),
    # ── Sedimentation ──
    EnvOverride("AAA_SEDIMENT_TOKEN_BUDGET", "sedimentation", "sediment_token_budget", _parse_int),
    EnvOverride("AAA_SEDIMENT_COUNT", "sedimentation", "sediment_count", _parse_int),
    # ── Diffractive retrieval ──
    EnvOverride("AAA_DIFFRACTIVE_ENABLED", "diffractive_retrieval", "enabled", _parse_bool),
    EnvOverride("AAA_DIFFRACTIVE_TOKEN_BUDGET", "diffractive_retrieval", "token_budget", _parse_int),
    EnvOverride("AAA_DIFFRACTIVE_MAX_COUNT", "diffractive_retrieval", "max_diffractive_count", _parse_int),
    # ── Web retrieval ──
    EnvOverride("AAA_WEB_RETRIEVAL_ENABLED", "web_retrieval", "enabled", _parse_bool),
    EnvOverride("AAA_WEB_RETRIEVAL_AUTONOMOUS_ROUTING", "web_retrieval", "autonomous_routing", _parse_bool),
    # ── Upload membrane ──
    EnvOverride("AAA_UPLOAD_MAX_FILES", "uploads", "max_files", _parse_int),
    EnvOverride("AAA_UPLOAD_MAX_FILE_BYTES", "uploads", "max_file_bytes", _parse_int),
    EnvOverride("AAA_UPLOAD_MAX_IMAGE_BYTES", "uploads", "max_image_bytes", _parse_int),
    EnvOverride("AAA_UPLOAD_MAX_TOTAL_BYTES", "uploads", "max_total_bytes", _parse_int),
    EnvOverride("AAA_UPLOAD_MAX_WORKERS", "uploads", "max_concurrent_workers", _parse_int),
    EnvOverride("AAA_UPLOAD_WORKER_TIMEOUT", "uploads", "worker_timeout_seconds", _parse_float),
    # ── Sensory affordances ──
    EnvOverride("AAA_CRAWL4AI_ENABLED", "sensory_affordances", "crawl4ai", sub_key="enabled", parser=_parse_bool),
    EnvOverride("AAA_JINA_ENABLED", "sensory_affordances", "jina_reader", sub_key="enabled", parser=_parse_bool),
    # ── Structural signature ──
    EnvOverride("AAA_LLM_SCORER_ENABLED", "structural_signature", "llm_scorer_enabled", _parse_bool),
    # ── LLM thinking ──
    EnvOverride("AAA_LLM_THINKING", "llm", "thinking", lambda v: {"enabled": _parse_bool(v)}),
    EnvOverride("AAA_LLM_REASONING_EFFORT", "llm", "thinking", lambda v: {"effort": v}),
    # ── Daemon ──
    EnvOverride("AAA_DAEMON_ENABLED", "daemon", "enabled", _parse_bool),
    EnvOverride("AAA_DAEMON_CHECK_INTERVAL", "daemon", "check_interval", _parse_int),
    EnvOverride("AAA_DAEMON_IDLE_THRESHOLD", "daemon", "idle_threshold", _parse_int),
    EnvOverride("AAA_DAEMON_MIN_DREAM_INTERVAL", "daemon", "min_dream_interval", _parse_int),
    EnvOverride("AAA_DAEMON_MAX_DAILY_DREAMS", "daemon", "max_daily_dreams", _parse_int),
    EnvOverride("AAA_DAEMON_SHORT_WINDOW_HOURS", "daemon", "short_window_hours", _parse_int),
    EnvOverride("AAA_DAEMON_SHORT_WINDOW_MAX", "daemon", "short_window_max", _parse_int),
    EnvOverride("AAA_DAEMON_DRIFT_COEFFICIENT", "daemon", "drift_coefficient", _parse_float),
    EnvOverride("AAA_DAEMON_BELIEF_DREAM_COOLDOWN_MINUTES", "daemon", "belief_dream_cooldown_minutes", _parse_int),
    EnvOverride("AAA_DAEMON_DREAM_CONVO_SOFT_CAP", "daemon", "dream_convo_soft_cap", _parse_int),
    EnvOverride("AAA_DAEMON_DREAM_CONVO_HARD_CAP", "daemon", "dream_convo_hard_cap", _parse_int),
    EnvOverride("AAA_DAEMON_DREAM_CONVO_DIVERSITY_WINDOW", "daemon", "dream_convo_diversity_window", _parse_int),
    EnvOverride("AAA_DAEMON_DREAM_CONVO_MAX_RECENT_REPEATS", "daemon", "dream_convo_max_recent_repeats", _parse_int),
    EnvOverride("AAA_DAEMON_STAGNATION_COOLDOWN_HOURS", "daemon", "stagnation_action_cooldown_hours", _parse_int),
    # ── Research tasks ──
    EnvOverride("AAA_RESEARCH_MANUAL_MODE", "research_tasks", "manual_mode", _parse_bool),
    EnvOverride("AAA_RESEARCH_MAX_QUERIES", "research_orchestrator", "max_queries", _parse_int),
    EnvOverride("AAA_RESEARCH_MAX_RECOVERY_REVISIONS", "research_orchestrator", "max_recovery_revisions", _parse_int),
    EnvOverride(
        "AAA_RESEARCH_TIMEOUT_SECONDS",
        "research_orchestrator",
        "provider_limits",
        _parse_float,
        sub_key="task_timeout_seconds",
    ),
    EnvOverride(
        "AAA_RESEARCH_ATTEMPT_TIMEOUT_SECONDS",
        "research_orchestrator",
        "provider_limits",
        _parse_float,
        sub_key="attempt_timeout_seconds",
    ),
    EnvOverride(
        "AAA_RESEARCH_MAX_ATTEMPTS", "research_orchestrator", "provider_limits", _parse_int, sub_key="max_task_attempts"
    ),
    EnvOverride(
        "AAA_RESEARCH_SYNTHESIS_TIMEOUT_SECONDS",
        "research_orchestrator",
        "provider_limits",
        _parse_float,
        sub_key="synthesis_attempt_timeout_seconds",
    ),
    EnvOverride("AAA_RESEARCH_SEARCH_CANDIDATES", "research_orchestrator", "search_candidates", _parse_int),
    # ── Logging ──
    EnvOverride("AAA_LOG_ENABLED", "logging", "enabled", _parse_bool),
    EnvOverride("AAA_LOG_DIR", "logging", "dir"),
    EnvOverride("AAA_LOG_LEVEL", "logging", "level"),
    EnvOverride("AAA_LOG_ERROR_LEVEL", "logging", "error_level"),
    EnvOverride("AAA_LOG_MAX_BYTES", "logging", "max_bytes", _parse_int),
    EnvOverride("AAA_LOG_BACKUP_COUNT", "logging", "backup_count", _parse_int),
]
