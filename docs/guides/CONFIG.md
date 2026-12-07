# Configuration Reference

AAA is configured through two layers: `config.yaml` (defaults) and
environment variables (`.env` overrides). Env vars take precedence.

## config.yaml

```yaml
# ── Database ──────────────────────────────────────
database:
  path: "data/aaa.db"          # SQLite file (relative to backend/)

# ── Embeddings ────────────────────────────────────
embedding:
  model: "all-MiniLM-L6-v2"    # Any sentence-transformers model
  device: "cpu"                # cpu | cuda
  offline: true                # true: load from cache (no HF hub checks)
                               # false: always check HF hub for updates
                               # When offline=true and model not cached,
                               # it auto-downloads once, then stays offline.
  # cache_dir: ""              # optional: custom HuggingFace cache directory

# ── LLM Provider ─────────────────────────────────
llm:
  provider: "openrouter"       # openrouter | deepseek | openai_compatible
  cooldown_seconds: 300        # Cooldown in seconds for exhausted keys/models (default: 300)
  model: ""                    # Leave empty → auto from provider
  api_base: ""                 # Leave empty → auto from provider
  thinking:
    enabled: false             # Chain-of-thought reasoning
    effort: "high"             # high | max (DeepSeek-v4 only)
  default_params:
    temperature: 0.7            # Ignored when thinking=enabled
    # The chat endpoint now returns `model_used` and `provider_used`
    # fields in the response payload, indicating which LLM model and provider produced the output.
    max_tokens: 16384           # Default per-response token cap. Overridable per-request.
    # When the LLM hits the max_tokens limit (finish_reason="length"),
    # the response payload includes `truncated: true` and `finish_reason`.
    # The MCP server requests max_tokens=16384 and surfaces truncation warnings.
    # The web UI displays a truncation banner on affected messages.

# ── Pipeline ─────────────────────────────────────
pipeline:
  modules:                     # Ordered processing stages
    - embedder
    - structural_scorer
    - perception
    - conversation_metrics
    - context_collector
    - consolidation_checkpoint
    - sedimentation_retrieval
    - diffractive_retrieval
    - prompt_assembler
    - homeostatic_regulator
    - llm_client

# ── Personality ──────────────────────────────────
personality:
  path: "config/personality/identity.yaml"   # Agent self-definition

# ── Context ──────────────────────────────────────
context:
  max_history: 20              # Max messages fetched from DB
  max_tokens: 16384            # Hard cap for entire context window
  floating_window: 8           # Last N messages kept raw (uncompressed)
  caveman_enabled: true        # Strip filler words for messages outside window
  consolidate_threshold: 15    # Inject structured memory nodes into context every N messages
                                # (daemon also runs proactive consolidation; see daemon.* settings)

# ── Sedimentation ────────────────────────────────
sedimentation:
  enabled: true                # Cross-conversation retrieval
  sediment_token_budget: 2000  # Max tokens for cross-conversation messages
  sediment_count: 10           # Max number of sediment messages
  similarity_threshold: 0.3    # Minimum cosine similarity to include

# ── Diffractive Retrieval ────────────────────────
diffractive_retrieval:
  enabled: true                # Enable dynamic context perturbation under stagnation
  similarity_range_min: 0.45   # Minimum cosine similarity for nomadic Goldilocks zone
  similarity_range_max: 0.85   # Maximum cosine similarity for nomadic Goldilocks zone
  file_range_min: 0.35         # Minimum cosine similarity for dormant file chunk Goldilocks zone
  file_range_max: 0.75         # Maximum cosine similarity for dormant file chunk Goldilocks zone
  max_diffractive_count: 3     # Maximum number of items injected per turn
  token_budget: 1500           # Base token budget limit for diffractive context

# ── Homeostasis ──────────────────────────────────
homeostasis:
  pairwise_window: 5           # Prior human messages for similarity calc
  entropy_window: 5            # Window for rolling entropy
  agent_self_window: 5         # Prior agent messages for self-divergence

# ── Server ───────────────────────────────────────
server:
  host: "127.0.0.1"
  port: 8499

# ── Background Tasks ──────────────────────────────
# Models are tried in order. If one is rate-limited, the next is used.
# When all are exhausted, falls back to the fallback model.
background_llm:
  models:
    - "google/gemma-4-26b-a4b-it:free"
    - "nvidia/nemotron-nano-9b-v2:free"
    - "qwen/qwen3-next-80b-a3b-instruct:free"
  fallback_model: "openrouter/free"
  api_base: "https://openrouter.ai/api/v1"
  cooldown_seconds: 300        # Cooldown in seconds for exhausted keys/models (default: 300)

# ── Explicit Belief Admission ────────────────────
belief_admission:
  jev_shadow: true              # Advisory assessment only; human review still controls belief changes
belief_review:
  origin_intake:
    explicit_chat: false       # V2 opt-in; rollout remains gated
    explicit_dream: false
    passive_chat: false
    conversation_pattern: false
    scar_fold: false

# ── Vision Model Pool ─────────────────────────────
vision_llm:
  models:
    - "google_router/gemini-3.5-flash"
    - "google_router/gemini-3.1-flash-lite"
  fallback_model: "openrouter_router/google/gemma-4-26b-a4b-it:free"
  api_base: "https://openrouter.ai/api/v1"

# ── Structural Scorer ─────────────────────────────
# LLM-based 16-dimensional cybernetic taxonomy scorer.
# Endpoint routing is resolved automatically from the model prefix
# (google_router/, deepseek_router/, nvidia_router/, openrouter_router/) — no api_base needed.
structural_llm:
  thinking:
    enabled: false            # Structural scoring defaults to fast mode
    effort: "low"
  models:
    - "google_router/gemini-3.5-flash"
    - "google_router/gemini-3.1-flash-lite"
  fallback_model: "openrouter_router/google/gemma-4-26b-a4b-it:free"
# ── Background Tasks ──────────────────────────────
background_llm:
  thinking:
    enabled: false
    effort: "low"
  models:
    - "google/gemma-4-26b-a4b-it:free"
  fallback_model: "openrouter/free"
  cooldown_seconds: 300        # Cooldown in seconds for rate-limited keys/models (default: 300)
```

The homeostatic regulator clamps chat temperature to a default range of `0.5`–`0.8` (base `0.7`, ADR-098). Collapse pressure still informs interventions and bounded penalty controls; stagnation-induced temperature surges remain deprecated, but it no longer enables thinking or increases the chat completion-token cap. Provider-configured thinking and explicit per-call overrides remain available. Provider logs include request/model metadata, finish reason, truncation state, output lengths, token usage when supplied, and effective controls. Empty, malformed, and non-text completions are logged without recording prompt or response text. On the normal Jev structural-scoring path, a response-local quality judgment is logged separately from the 16 structural dimensions; it does not change or retry the answer. See [ADR-099](../decisions/ADR-099-chat-response-quality-diagnostics.md) and [ADR-103](../decisions/ADR-103-disable-metric-triggered-thinking-escalation.md).

`belief_admission.jev_shadow` controls optional Jev advisory assessment on the unpromoted legacy explicit route. Disabling it leaves candidates in human review; it does not disable receipts or authorize admission. This setting is separate from `research_triage.enabled`.

`belief_review.origin_intake.explicit_chat` and `explicit_dream` are independent strict boolean flags, default false. T6 implements these routes locally; production enablement remains T18. Migration 065 retains an agent/origin promotion marker. Once promoted, disabling its flag records paused v2 encounters and cannot restore the legacy writer. V2 evaluation remains T9 work: T6 returns unavailable/abstained checkpoints with `v2_evaluator_pending_T9` or `origin_paused`. It does not call Jev on v2 or grant adoption authority. See [ADR-119](../decisions/ADR-119-explicit-belief-origin-intake.md) and [Report 053](../reports/053-belief-v2-explicit-intake/README.md).

T7 adds strict boolean `passive_chat`, `conversation_pattern` and `scar_fold` flags with the same default-off promotion/pause rules. Passive scope/time remain unresolved; pattern ancestry is unavailable when originating messages are absent. These routes record abstained checkpoints, never independent warrant or adoption. Scar-fold's unsafe empty-set legacy fallback is repaired globally to a pending proposal even when its v2 flag is off; legacy activity updates on existing beliefs remain separate. Scar batches above 16 segments raise a visible validation failure. No T7 production enablement has occurred. See [ADR-120](../decisions/ADR-120-passive-belief-origin-intake.md) and [Report 054](../reports/054-belief-v2-passive-intake/README.md).

## Stateful Model Pool & Fallback Prioritization

When utilizing model pools (such as the `background_llm`, `vision_llm`, or `structural_llm` model lists), the system utilizes a stateful routing client that optimizes key usage and latency:

1. **State Retention**: The model pool client caches the last working model (`_last_model_used`).
2. **Prioritization**: When a fallback switch occurs, subsequent calls prioritize the working fallback model first to avoid spinning through previously failing/rate-limited keys and endpoints.
3. **Fallback Period Expiration**: If the elapsed time since the switch exceeds the configured `cooldown_seconds` (default: 300 seconds), priority resets and the system attempts to route to the primary/preferred model again.
4. **Key Rotation & Cooldowns**: Individual API keys and models that hit rate limits are put on cooldown for `cooldown_seconds` (default 300) before the system will attempt to utilize them again. NVIDIA requests try each configured key in order for up to three rounds; rate-limited rounds wait 10 seconds, then 20 seconds. Authentication-rejected credentials cool immediately. Research attempt scopes use one pass to preserve their shared attempt/deadline budget. Other HTTP and transport failures do not rotate NVIDIA credentials.

## Environment Variables

All env vars are optional overrides. Copy `.env.example` to `.env`.

### Provider Selection

| Variable | Values | Default |
|----------|--------|---------|
| `AAA_LLM_PROVIDER` | `openrouter`, `deepseek`, `openai_compatible` | `openrouter` |
| `AAA_LLM_MODELS` | Comma-separated model IDs, tried in order (use a single entry for one model) | Provider default |
| `AAA_LLM_API_BASE` | Full URL | Provider default |

### API Keys

| Variable | Provider | Get it from |
|----------|----------|-------------|
| `AAA_LLM_API_KEY` | openrouter | [openrouter.ai/keys](https://openrouter.ai/keys) |
| `AAA_DEEPSEEK_API_KEY` | deepseek | [platform.deepseek.com/api_keys](https://platform.deepseek.com/api_keys) |
| `AAA_NVIDIA_API_KEY` | NVIDIA hosted NIM; ordered comma-separated keys are tried as primary then fallback | [build.nvidia.com](https://build.nvidia.com/) |

The correct key is automatically selected based on `AAA_LLM_PROVIDER`.

### OpenRouter Provider Preferences

| Variable | Values | Description |
|----------|--------|-------------|
| `AAA_OPENROUTER_PROVIDER_ORDER` | Comma-separated list (e.g. `Chutes,DeepInfra`) | Default ordered list of provider slugs to prioritize for model routing |
| `AAA_OPENROUTER_ALLOW_FALLBACKS` | `true`, `false` | Enable or disable automatic fallbacks to non-ordered hosts |
| `AAA_OPENROUTER_PROVIDER_IGNORE` | Comma-separated list | List of provider slugs to exclude from routing |
| `AAA_OPENROUTER_PROVIDER_ONLY` | Comma-separated list | Whitelist of provider slugs allowed for routing |
| `AAA_OPENROUTER_PROVIDERS_MAP` | JSON object mapping model slug/pattern to providers | Per-model routing map for model pools (e.g. `{"deepseek/deepseek-chat": "Chutes,DeepInfra", "meta-llama/*": "Together"}`) |

*Note*: If no provider preference is specified for a given model (and global `AAA_OPENROUTER_PROVIDER_ORDER` is empty), no `provider` parameter is sent in the request body, letting OpenRouter perform default automatic routing.

### Thinking Mode

| Variable | Values | Default |
|----------|--------|---------|
| `AAA_LLM_THINKING` | `true`, `false` | `false` |
| `AAA_LLM_REASONING_EFFORT` | `high`, `max` | `high` |

Only meaningful for DeepSeek-v4-pro/v4-flash. When enabled, `temperature`
and `top_p` are silently ignored by the model.

**Per-request override**: Prompt YAML files (e.g. `orchestrator_planner.yaml`)
can declare `thinking: {enabled: true, effort: "high"}` to enable thinking
for that specific LLM call, independent of the global setting. All background
task prompt YAMLs declare their thinking preference inline. See
ADR-021 for details.

**Prompt compression**: Structural and lightweight background task prompts
use caveman-encoded grammar (dropped articles/filler, symbols, struct notation)
to reduce input tokens by ~50-60%. Reflective tasks (consolidation, summarization,
skill/belief refinement) retain full prose prompts. The compressed prompts carry
an `output_format` field with explicit JSON schemas to constrain model output.

### Embedding

| Variable | Values | Default |
|----------|--------|---------|
| `AAA_EMBEDDING_MODEL` | Any sentence-transformers model | `all-MiniLM-L6-v2` |
| `AAA_EMBEDDING_DEVICE` | `cpu`, `cuda` | `cpu` |
| `AAA_EMBEDDING_OFFLINE` | `true`, `false` | `true` |
| `AAA_EMBEDDING_CACHE_DIR` | Path to cache directory | HuggingFace default |

When `offline=true` (default), the model loads from the local HuggingFace
cache without any network calls. If the model hasn't been downloaded yet,
it automatically fetches it once from HuggingFace and then uses the cache.
Set to `false` if you want the model to check for updates on every startup.

### Server

| Variable | Default |
|----------|---------|
| `AAA_SERVER_HOST` | `127.0.0.1` |
| `AAA_SERVER_PORT` | `8499` |

### Personality

| Variable | Default |
|----------|---------|
| `AAA_IDENTITY_PATH` | `config/personality/identity.yaml` |

The identity file defines the agent's name, system prompt, traits, voice,
expertise, beliefs, and behaviors. The agent name drives the UI header
and is stored as `agent_id` in every database row for multi-agent support.

### Background Tasks

| Variable | Default | Description |
|----------|---------|-------------|
| `AAA_BACKGROUND_MODELS` | (from config.yaml) | Comma-separated model list, tried in order (use a single entry for one model) |
| `AAA_BACKGROUND_FALLBACK_MODEL` | `openrouter/free` | Model used when all pool models are rate-limited |
| `AAA_BACKGROUND_API_BASE` | `https://openrouter.ai/api/v1` | API base for background models |
| `AAA_BACKGROUND_API_KEY` | (inherits `AAA_LLM_API_KEY`) | Optional separate API key |
| `AAA_BACKGROUND_THINKING` | `false` | Enable thinking for background tasks (overrides config default) |

### Vision Model Pool

| Variable | Default | Description |
|----------|---------|-------------|
| `AAA_VISION_MODELS` | — | Comma-separated list of vision-capable models, tried in order (use a single entry for one model) |
| `AAA_VISION_FALLBACK_MODEL` | — | Model used when all vision pool models are rate-limited or fail |
| `AAA_VISION_API_BASE` | `https://openrouter.ai/api/v1` | API base for vision models |
| `AAA_VISION_API_KEY` | (inherits `AAA_LLM_API_KEY`) | Optional separate API key |

### Structural Scorer

| Variable | Default | Description |
|----------|---------|-------------|
| `AAA_LLM_SCORER_ENABLED` | `true` | Enable/disable LLM-based structural scoring |
| `AAA_STRUCTURAL_MODELS` | — | Comma-separated list of models for structural analysis, tried in order (use a single entry for one model) |
| `AAA_STRUCTURAL_FALLBACK_MODEL` | — | Model used when all pool models are rate-limited |
| `AAA_STRUCTURAL_API_BASE` | (auto-routed from prefix) | API base for structural models |
| `AAA_STRUCTURAL_API_KEY` | (inherits `AAA_LLM_API_KEY`) | Optional separate API key for structural tasks |
| `AAA_STRUCTURAL_THINKING` | `false` | Enable thinking for structural scoring (overrides config default) |

### Database

| Variable | Default |
|----------|---------|
| `AAA_DB_PATH` | `data/aaa.db` |

### Context & Sedimentation

| Variable | Values | Default |
|----------|--------|---------|
| `AAA_CONTEXT_MAX_TOKENS` | Any integer | `16384` (from `config.yaml`) |
| `AAA_CONTEXT_FLOATING_WINDOW` | Any integer | `8` (from `config.yaml`) |
| `AAA_CONTEXT_CAVEMAN` | `true`, `false` | `true` (from `config.yaml`) |
| `AAA_CONTEXT_CONSOLIDATE_THRESHOLD` | Any integer | `15` (from `config.yaml`) |
| `AAA_SEDIMENT_TOKEN_BUDGET` | Any integer | `2000` (from `config.yaml`) |
| `AAA_SEDIMENT_COUNT` | Any integer | `10` (from `config.yaml`) |
| `AAA_DIFFRACTIVE_ENABLED` | `true`, `false` | `true` (from `config.yaml`) |
| `AAA_DIFFRACTIVE_TOKEN_BUDGET` | Any integer | `1500` (from `config.yaml`) |
| `AAA_DIFFRACTIVE_MAX_COUNT` | Any integer | `3` (from `config.yaml`) |

### Additional API Keys

| Variable | Description |
|----------|-------------|
| `AAA_GOOGLE_API_KEY` | Google Gemini API key(s); comma-separated for key rotation fallback |
| `AAA_GOOGLE_API_BASE` | Google Gemini API base URL (default: `https://generativelanguage.googleapis.com`) |
| `AAA_DEEPSEEK_API_BASE` | DeepSeek API base URL override (default: `https://api.deepseek.com`) |
| `AAA_NVIDIA_API_BASE` | NVIDIA hosted NIM base URL (default: `https://integrate.api.nvidia.com/v1`) |

### Web Retrieval & Probing

| Variable | Values | Default | Description |
|----------|--------|---------|-------------|
| `AAA_WEB_RETRIEVAL_ENABLED` | `true`, `false` | `false` | Enable web search / retrieval for autonomous research |
| `AAA_WEB_RETRIEVAL_AUTONOMOUS_ROUTING` | `true`, `false` | `false` | Allow the LLM to autonomously decide when to probe the web |

### Sensory Affordances (Web Fetch Backends)

| Variable | Values | Default | Description |
|----------|--------|---------|-------------|
| `AAA_JINA_ENABLED` | `true`, `false` | `false` | Enable Jina Reader for single-URL markdown extraction (free tier available) |
| `AAA_CRAWL4AI_ENABLED` | `true`, `false` | `false` | Enable self-hosted Crawl4AI Playwright-based crawler (free, open source) |
| `AAA_JINA_API_KEY` | String | — | Optional Jina API key for higher rate limits |
| `AAA_FIRECRAWL_API_KEY` | String | — | Optional Firecrawl API key (1,000 free credits/month) |

### Autopoietic Dream Daemon

| Variable | Values | Default | Description |
|----------|--------|---------|-------------|
| `AAA_DAEMON_ENABLED` | `true`, `false` | `false` | Master toggle for the dream daemon (machine sleep engine) |
| `AAA_DAEMON_CHECK_INTERVAL` | Seconds (int) | `60` | Seconds between trigger evaluations |
| `AAA_DAEMON_IDLE_THRESHOLD` | Seconds (int) | `1800` | Seconds of human inactivity before dreaming begins |
| `AAA_DAEMON_MIN_DREAM_INTERVAL` | Seconds (int) | `3600` | Minimum seconds between successful dreams |
| `AAA_DAEMON_MAX_DAILY_DREAMS` | Count (int) | `30` | Maximum dreams permitted per 24-hour window |
| `AAA_DAEMON_DRIFT_COEFFICIENT` | Float | `0.00001` | Decay speed of beliefs during sleep |
| `AAA_DAEMON_BELIEF_DREAM_COOLDOWN_MINUTES` | Minutes (int) | `2880` | Minimum minutes between dreams about the same belief |
| `AAA_DAEMON_DREAM_CONVO_SOFT_CAP` | Count (int) | `8` | Soft message threshold before biasing toward topic closure |
| `AAA_DAEMON_DREAM_CONVO_HARD_CAP` | Count (int) | `12` | Hard message cap triggering `dream:closed` terminal diffraction |
| `AAA_DAEMON_DREAM_CONVO_DIVERSITY_WINDOW` | Count (int) | `4` | Lookback window across recent dream cycles |
| `AAA_DAEMON_DREAM_CONVO_MAX_RECENT_REPEATS` | Count (int) | `2` | Max repeats in lookback window before diversification |
| `AAA_DAEMON_STAGNATION_COOLDOWN_HOURS` | Hours (int) | `24` | Cooldown after handling stagnation on an unchanged idle conversation |

### Belief Ecosystem & Turn-Based Decay

Beliefs do not suffer wall-clock time decay during user inactivity. Instead, decay is relational and turn-driven, occurring only during active conversations and dream cycles.

```yaml
# config.yaml
belief_ecosystem:
  crystallization_threshold: 0.5
  collapse_mass_threshold: 0.02
  fade_mass_threshold: 0.001
  turn_decay:
    enabled: true
    decay_per_turn: 0.0001        # Gentle decrement per turn to unengaged beliefs
    crystallized_floor: 0.55      # Protected lower bound preventing disuse collapse
  wall_clock_decay:
    enabled: false                # Inactivity during silence does NOT decay beliefs
```

### Research Architecture (Rhizome + Metabolic)

| Variable | Values | Default | Description |
|----------|--------|---------|-------------|
| `AAA_RESEARCH_*` | — | — | Research-specific environment overrides (wildcard prefix) |
| `AAA_RHIZOME_MAX_DEPTH` | Integer | `3` | Default recursion depth for rhizomatic research |
| `AAA_RHIZOME_MAX_BREADTH` | Integer | `4` | Default parallel paths for rhizomatic research |
| `AAA_METABOLIC_SESSION_USD` | Float (USD) | `1.00` | Hard spending cap per research session |
| `AAA_RESEARCH_MANUAL_MODE` | `true`, `false` | `false` | Queue tasks without auto-execution; user clicks "▶ Run" to start each task. Useful for debugging and iteration. |

### Authentication

| Variable | Values | Default | Description |
|----------|--------|---------|-------------|
| `AAA_PASSWORD` | String | — | Enables protected API access and browser login; unset/empty disables authentication |
| `AAA_SESSION_TTL` | Integer (seconds) | `604800` (7 days) | Lifetime of browser session cookie in seconds |


Browser login exchanges the password for an opaque `aaa_session` cookie. The password is not stored in browser storage; old `aaa_password` localStorage entries are removed. API clients can continue using `Authorization: Bearer <AAA_PASSWORD>`. Credentials are never accepted in query strings.

| Method | Endpoint | Contract |
|--------|----------|----------|
| GET | `/api/auth/verify` | Returns `{status, auth_enabled}`; HTTP 200 alone does not indicate successful authentication |
| POST | `/api/auth/session` | Validates the password in the Authorization header and issues a browser session |
| DELETE | `/api/auth/session` | Revokes the current session and clears its cookie |

The session cookie is HttpOnly, SameSite=Strict, and scoped to `/api`. Sessions expire seven days after issuance by default (configurable via `AAA_SESSION_TTL`) and are stored as hashed opaque tokens in the configured SQLite database, with a maximum of 1,024 records. Logout revokes the current session; records survive server restarts, and password changes invalidate existing sessions when checked. At capacity, issuing a session evicts the oldest one.

Session creation and deletion require the exact public Origin and `X-AAA-CSRF: 1`. Other cookie-authenticated mutations require the same checks; protected cookie reads reject an explicitly foreign Origin. The frontend's `apiFetch` supplies the custom header, while the browser supplies Origin where required. Bearer-only API requests retain their existing behavior.

Deployment requirements:

- Remote browser access requires HTTPS; cookies are Secure outside plain-HTTP `localhost`, `127.0.0.1`, and `::1` development.
- Serve the frontend and `/api` under the same public origin. Reverse proxies must preserve public Host and convey the original HTTPS scheme through correctly trusted forwarding headers. Do not trust forwarding headers from arbitrary clients.
- Workers on one host may share sessions through the configured SQLite database. Separate hosts need shared session storage and SQLite-compatible coordination.
- A protected 401 locks the frontend and clears its notification state. Malformed auth responses or backend outages fail closed.

See [ADR-096](../decisions/ADR-096-browser-sessions-and-frontend-request-ownership.md) for the design and [SETUP.md](SETUP.md#browser-login-and-proxy-troubleshooting) for troubleshooting.

### Agent Flux

| Variable | Values | Default | Description |
|----------|--------|---------|-------------|
| `AAA_AGENT_FLUX` | `true`, `false` | `false` | Toggle to enable editing, adding, and deleting skills directly in the Agent UI page and backend APIs. |

## Provider Defaults

Without `AAA_LLM_MODELS` or `AAA_LLM_API_BASE` set, these auto-apply:

| `AAA_LLM_PROVIDER` | Default model | Default base URL |
|---|---|---|
| `openrouter` | `deepseek/deepseek-chat` | `https://openrouter.ai/api/v1` |
| `deepseek` | `deepseek-v4-pro` | `https://api.deepseek.com` |
| `openai_compatible` | `deepseek-v4-pro` | `https://api.deepseek.com` |

## Example Configurations

### OpenRouter with DeepSeek

```bash
# .env
AAA_LLM_PROVIDER=openrouter
AAA_LLM_API_KEY=sk-or-v1-abc123
```

Uses OpenRouter's `deepseek/deepseek-chat` by default.

### DeepSeek Direct with Thinking

```bash
# .env
AAA_LLM_PROVIDER=deepseek
AAA_DEEPSEEK_API_KEY=sk-abc123
AAA_LLM_THINKING=true
AAA_LLM_REASONING_EFFORT=high
```

Uses DeepSeek's `deepseek-v4-pro` with chain-of-thought.

### Custom Provider

```bash
# .env
AAA_LLM_PROVIDER=openai_compatible
AAA_LLM_API_KEY=sk-local-abc
AAA_LLM_MODELS=llama-3-8b
AAA_LLM_API_BASE=http://localhost:11434/v1
```

Points at a local Ollama or vLLM instance.

### Background Tasks Model Pool

```bash
# .env — prioritized model pool with fallback
AAA_BACKGROUND_MODELS=google/gemma-4-26b-a4b-it:free,nvidia/nemotron-nano-9b-v2:free
AAA_BACKGROUND_FALLBACK_MODEL=openrouter/free
AAA_BACKGROUND_API_BASE=https://openrouter.ai/api/v1
```

Models are tried in order. If one is rate-limited, the next is used.
When all are exhausted, falls back to `fallback_model`.

For a single model, just include one entry in `AAA_BACKGROUND_MODELS`:
```bash
AAA_BACKGROUND_MODELS=google/gemma-4-26b-a4b-it:free
```

### Vision Model Pool

```bash
# .env
AAA_VISION_MODELS=google_router/gemini-3.5-flash,google_router/gemini-3.1-flash-lite,openrouter_router/google/gemma-4-26b-a4b-it:free
AAA_VISION_FALLBACK_MODEL=openrouter_router/google/gemma-4-26b-a4b-it:free
```

Independently configurable vision-capable model pool. When an image asset is ingested, requests are routed through this pool in order. If a model fails or is rate-limited, the system automatically falls back to the next model in the pool.

### Background API

```bash
# Generate conversation title
curl -X POST http://localhost:8499/api/background \
  -H "Content-Type: application/json" \
  -d '{"action": "generate_title", "text": "Hello, I want to discuss..."}'

# Summarize text
curl -X POST http://localhost:8499/api/background \
  -H "Content-Type: application/json" \
  -d '{"action": "summarize", "text": "Long conversation text..."}'

# Consolidate memory
curl -X POST http://localhost:8499/api/background \
  -H "Content-Type: application/json" \
  -d '{"action": "consolidate", "context": {"messages": [...]}}'
```

See [ADR-006](../decisions/ADR-006-background-tasks.md) for full design rationale.

### Structural Scorer Model Pool

```bash
# .env — LLM-based 16-dim cybernetic signature scoring
AAA_LLM_SCORER_ENABLED=true
AAA_STRUCTURAL_MODELS=google_router/gemini-3.5-flash,google_router/gemini-3.1-flash-lite,openrouter_router/google/gemma-4-26b-a4b-it:free
AAA_STRUCTURAL_FALLBACK_MODEL=openrouter_router/google/gemma-4-26b-a4b-it:free
# AAA_STRUCTURAL_API_KEY=  # optional: inherits AAA_LLM_API_KEY by default
```

Model prefix routing is automatic — `google_router/` uses the Google Gemini API endpoint, `nvidia_router/` uses NVIDIA hosted NIM, and `openrouter_router/` uses OpenRouter. No `AAA_STRUCTURAL_API_BASE` is required unless routing to a custom proxy.

NVIDIA model pools use Nemotron. Legacy `nvidia_router/deepseek-ai/...` entries in model pools, fallback models, or per-call overrides are replaced with `nvidia_router/nvidia/nemotron-3-super-120b-a12b`, with a startup/request warning. This preserves the operator's model policy when a VPS retains an older `.env`; other providers' DeepSeek routes are unaffected. Remove the obsolete entries from `AAA_LLM_MODELS`, `AAA_BACKGROUND_MODELS`, and `AAA_STRUCTURAL_MODELS` when updating that file. Restart the backend to reload environment configuration. A NVIDIA-only pool can be configured as:

```dotenv
AAA_LLM_MODELS=nvidia_router/nvidia/nemotron-3-super-120b-a12b,nvidia_router/nvidia/nemotron-3-ultra-550b-a55b
```

Use the same list for background or structural pools if those should also run exclusively through NVIDIA. This changes provider selection; the existing provider deadlines and failure reporting still apply.

To disable LLM scoring (use only lexicon + topology scorers):
```bash
AAA_LLM_SCORER_ENABLED=false
```

To disable LLM scoring for a single request, send `"include_structural_scoring": false` in the chat payload (the MCP server does this by default).

---

## See Also

*   [Optional Docling PDF Fallback](DOCLING.md) — `AAA_DOCLING_ENABLED=false` by default; standard parser first, bounded CPU fallback on degraded extraction.
*   [Easy Quickstart Guide](QUICKSTART_NON_TECHNICAL.md) — Walkthrough for local setup.
*   [Setup & Deployment Guide](SETUP.md) — Advanced setup and database seeding.
*   [Agent Personality Customization Guide](CUSTOMIZE_PERSONALITY.md) — Configuring identity, beliefs, skills, and prompts.
*   [Documentation Index](../README.md) — Navigation hub for all architecture documents.

### Research V2 rollout settings

`research_orchestrator.action_receipts_enabled: true` enables durable V2 policy for new tasks. Existing tasks retain frozen policy. Jev research triage remains off; PDF parsing remains standard-first with optional `AAA_DOCLING_ENABLED=false` by default. Allow branching is a per-task creation checkbox, unchecked by default; it requests `bounded_auto` with a frozen user covenant and qualified source witnesses. NVIDIA branch cost reservations use the user's free-price assumption; actual billing remains unknown. See [rollout instructions](RESEARCH_V2_ROLLOUT.md) and [ADR 113](../decisions/ADR-113-research-v2-authorized-rollout.md).


## Research cycle and recovery limits

`AAA_RESEARCH_MAX_QUERIES=6` limits search queries in **every cycle**, including reflection. Values above six are clamped; smaller values allow shorter cycles. Up to five direct URL pointers remain a separate acquisition group. Research depth controls the maximum cycle count; evaluation can stop earlier when sufficient evidence is available.

`AAA_RESEARCH_TIMEOUT_SECONDS=1800` is the default 30-minute execution watchdog (maximum 3600 seconds). It bounds runaway work and stalled provider calls. `AAA_RESEARCH_MAX_ATTEMPTS=128` bounds provider attempts per execution revision (maximum 256). Per-request limits remain four attempts. Provider attempts default to 600 seconds (maximum 600), controlled by `AAA_RESEARCH_ATTEMPT_TIMEOUT_SECONDS`; synthesis has a separate 600-second limit controlled by `AAA_RESEARCH_SYNTHESIS_TIMEOUT_SECONDS`. The HTTP timeout defaults to 600 seconds (`AAA_LLM_TIMEOUT`). The remaining execution deadline can shorten any attempt. Money, acquisition and branching limits remain enforced. Configuration is frozen when an execution starts.

Main-model research synthesis requests up to 32,768 output tokens to avoid truncating large reports. Its effective attempt duration is still capped by `AAA_RESEARCH_SYNTHESIS_TIMEOUT_SECONDS`, `AAA_LLM_TIMEOUT`, and the frozen task deadline. For a long synthesis, keep the synthesis-specific and HTTP timeouts at 600 seconds; general provider attempts can use a lower limit.

Use **Rerun step** on the failed phase in the existing research. Explicit recovery creates a new bounded execution revision with the current configured limits. It retains source text, successful analyses and previous findings, and only calls the model for missing or failed analyses. The original failed action and provider receipts remain unchanged. Recovery gets a new deadline and provider-attempt allowance. `AAA_RESEARCH_MAX_RECOVERY_REVISIONS=64` controls the same-task recovery ceiling (range 1..256); existing tasks can continue recovery after deployment without migration. Every revision remains bounded by its watchdog and provider-attempt allowance. Running phases, unfinished actions and running subresearch must resolve before recovery. Family-wide branching attempt limits remain cumulative.

Automatic mode resumes the remaining pipeline after the recovered phase. Manual mode waits for the next step. Recovery does not silently replay an expired task at server startup, and does not renew existing branch consent or child allocations.

## Daily review email

Set `AAA_DAILY_EMAIL_ENABLED=true` on the instance responsible for delivery. Keep
it disabled on other instances that use separate databases, such as a local
checkout, to avoid sending the same review twice.

The worker sends the previous completed UTC review day at
`AAA_DAILY_EMAIL_HOUR=8` in `AAA_DAILY_EMAIL_TIMEZONE=Asia/Shanghai`. It checks on
startup and every five minutes, and catches up with the latest due review after
an outage. It reuses a cached summary or generates one through the existing
background provider. The email contains HTML with rendered Markdown, supported
application links, memory nodes, evolution and activity, plus a plain-text fallback.

Configure `AAA_DAILY_EMAIL_TO`, `AAA_SMTP_HOST`, `AAA_SMTP_PORT` (465 for TLS or
587 for STARTTLS), `AAA_SMTP_USER` (also the sender address), and
`AAA_SMTP_PASSWORD` in the server's private environment. Titan requires third-party
mail access; accounts with two-factor authentication need an application password.
Do not commit mailbox credentials. See [Titan's SMTP setup](https://support.titan.email/hc/en-us/articles/4405162224665-Configuring-Titan-on-Email-Scripts).

Database migration `m071_daily_email` stores per-date, per-recipient delivery leases
and successful receipts. Failed attempts retry after five minutes. A crash after
SMTP accepts a message but before its receipt is stored can cause a duplicate;
SMTP does not provide exactly-once delivery. Logs record successful review dates.
Application links require the normal AAA login.
