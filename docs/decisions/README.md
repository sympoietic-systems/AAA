# Architecture Decision Records

This directory contains Architecture Decision Records (ADRs) for the
AAA project. Each ADR documents a significant architectural choice:
the context, the options considered, the decision, and its consequences.

## Format

```markdown
# ADR-NNN: Title

**Date:** YYYY-MM-DD
**Status:** proposed | accepted | deprecated | superseded
**Deciders:** [names]

## Context
What is the issue we're deciding?

## Options Considered
| Option | Pros | Cons |
|--------|------|------|

## Decision
What did we decide and why?

## Consequences
What becomes easier/harder?
```

## Index

| ADR | Title | Status | Date |
|-----|-------|--------|------|
| [ADR-127](ADR-127-belief-participation-selection.md) | Scoped belief participation and assembly receipts | accepted locally | 2026-10-11 |
| [001](ADR-001-personality-storage.md) | Personality Storage Strategy | accepted | 2026-05-20 |
| [002](ADR-002-skill-system.md) | Skill System Architecture | accepted | 2026-05-20 |
| [003](ADR-003-homeostatic-metrics.md) | Homeostatic Metrics | accepted | 2026-05-20 |
| [004](ADR-004-conversations-context-retrieval.md) | Conversation Model & Context Retrieval | accepted | 2026-05-20 |
| [005](ADR-005-perception-module.md) | Perception Module — File Upload & Sediment Retrieval | accepted | 2026-05-20 |
| [006](ADR-006-background-tasks.md) | Background Tasks — Autopoietic Self-Maintenance | accepted | 2026-05-21 |
| [007](ADR-007-context-compression.md) | Context Compression & Pruning | accepted | 2026-05-21 |
| [008](ADR-008-allostatic-metrics-refinements.md) | Allostatic Metrics Refinements | accepted | 2026-05-22 |
| [009](ADR-009-database-metrics-retrieval.md) | Database Metrics Retrieval & Test Integrity | accepted | 2026-05-22 |
| [010](ADR-010-multi-model-routing.md) | Stateful Multi-Model Routing, Key Rotation, and Metadata Persistence | accepted | 2026-05-22 |
| [011](ADR-011-rhizomatic-file-digestion-and-opacity.md) | Rhizomatic File Ingestion and Relational Opacity | accepted | 2026-05-22 |
| [012](ADR-012-conversation-pagination-and-lazy-loading.md) | Conversation Pagination, On-Demand Detail Loading, and Render Memoization | accepted | 2026-05-23 |
| [013](ADR-013-diffractive-retrieval.md) | Diffractive Retrieval and Stagnation Telemetry | accepted | 2026-05-23 |
| [014](ADR-014-structural-signature-engine.md) | 16-Dimensional Modular Structural Signature Engine | accepted | 2026-05-23 |
| [015](ADR-015-error-propagation-and-reprocessing.md) | Error Propagation and Manual Reprocessing for File Ingestion | accepted | 2026-05-24 |
| [016](ADR-016-extended-perception-and-web-retrieval.md) | Extended Perception, Exogenous Web Retrieval, and Prompts Centralization | accepted | 2026-06-01 |
| [017](ADR-017-dynamic-autopoietic-belief-metabolism.md) | Dynamic Autopoietic Belief Metabolism | accepted | 2026-06-02 |
| [018](ADR-018-ui-color-system-and-category-alignment.md) | UI Color System and Category Alignment | accepted | 2026-06-02 |
| [019](ADR-019-unified-document-belief-collision.md) | Unified Document Belief Collision Analysis | accepted | 2026-06-02 |
| [020](ADR-020-resumable-indexing-and-startup-scheduler.md) | Resumable Indexing and Startup Background Scheduler | accepted | 2026-06-02 |
| [021](ADR-021-thinking-suppression-two-speed-brain.md) | Thinking Suppression and Two-Speed Brain | accepted | 2026-06-03 |
| [022](ADR-022-semantic-knots-compaction.md) | Semantic Knots Compaction and Isomorphic Cross-Conversation Retrieval | accepted | 2026-06-03 |
| [023](ADR-023-autopoietic-dream-daemon.md) | Autopoietic Dream Daemon, Somatic Drift, and Memory Compaction | accepted | 2026-06-03 |
| [024](ADR-024-notes-and-selection-highlights.md) | Conversational Selection Highlights, Shared Entanglements, and Personal Notes | accepted | 2026-06-04 |
| [025a](ADR-025a-cross-conversation-sediment-injection-and-split-tensions.md) | Cross-Conversation Sediment Injection and Markdown Insight Rendering | accepted | 2026-06-04 |
| [025b](ADR-025b-self-annotation-and-scar-folds.md) | Self-Annotation and Scar Folds | accepted | 2026-06-04 |
| [026](ADR-026-decoupled-background-document-digestion.md) | Decoupled Background Document Digestion and Non-Blocking Event Loop | accepted | 2026-06-04 |
| [027](ADR-027-proto-belief-lifecycle-tension-ecology-self-tuning.md) | Proto-Belief Lifecycle, Tension Ecology, and Somatic Self-Tuning | accepted | 2026-06-05 |
| [028](ADR-028-structured-memory-nodes.md) | Structured Memory Nodes for Conversation Sedimentation | accepted | 2026-06-06 |
| [029](ADR-029-cross-conversation-sediment-file-fallback.md) | Cross-Conversation Sediment File Fallback | accepted | 2026-06-07 |
| [030](ADR-030-backend-modularity-refactoring.md) | Backend Modularity Refactoring | accepted | 2026-06-08 |
| [031](ADR-031-database-native-skill-system.md) | Database Native Skill System | accepted | 2026-06-09 |
| [032](ADR-032-branching-and-rhizomatic-conversations.md) | Branching and Rhizomatic Conversations | accepted | 2026-06-10 |
| [033](ADR-033-resonance-links.md) | Resonance Links: Agential, Asynchronous, and Spectral Co-Curation | accepted | 2026-06-10 |
| [034](ADR-034-decoupled-inscription-and-metabolization.md) | Decoupled Inscription and Metabolization | accepted | 2026-06-11 |
| [035](ADR-035-frontend-state-synchronization-and-render-optimizations.md) | URL State Synchronization, Render Memoization, and Trigger-based Telemetry | accepted | 2026-06-11 |
| [036](ADR-036-spatial-node-explorer-interface.md) | Spatial Node Explorer Interface | accepted | 2026-06-11 |
| [037](ADR-037-frontend-component-hierarchy-and-modularity.md) | Frontend Component Hierarchy and Modularity | accepted | 2026-06-11 |
| [038](ADR-038-creases-background-notifications-store.md) | Creases (Background Sediment Arrivals) and Pure JS Notification Store | accepted | 2026-06-11 |
| [039](ADR-039-cross-conversation-retro-links-and-active-message-focus.md) | Cross-Conversation Retro-links and Active Message Focus | accepted | 2026-06-11 |
| [040](ADR-040-subscriber-driven-telemetry-and-multi-type-notifications.md) | Subscriber-Driven Telemetry Polling and Multi-Type Notifications Store | accepted | 2026-06-11 |
| [041](ADR-041-robust-metrics-backfill-and-parent-inference.md) | Robust Metrics Backfill and Parent Inference | accepted | 2026-06-12 |
| [042](ADR-042-pipeline-registry-refactoring.md) | Pipeline Registry Refactoring | accepted | 2026-06-12 |
| [043](ADR-043-autonomous-skill-nucleation-and-refinement-daemon.md) | Autonomous Skill Nucleation and Refinement Daemon | accepted | 2026-06-12 |
| [044](ADR-044-dynamic-skill-accretion-and-updates.md) | Dynamic Skill Accretion and Updates | accepted | 2026-06-12 |
| [045](ADR-045-persistent-system-notifications.md) | Persistent System Notifications | accepted | 2026-06-13 |
| [046](ADR-046-belief-workshop-and-versioning-system.md) | Belief Workshop and Versioning System | accepted | 2026-06-13 |
| [047](ADR-047-belief-workshop-migration-and-quick-actions.md) | Belief Workshop Migration and Quick Actions | accepted | 2026-06-14 |
| [048](ADR-048-dynamic-autopoietic-personality-cascade.md) | Dynamic Autopoietic Personality Cascade | accepted | 2026-06-14 |
| [049](ADR-049-memory-system-sclerosis-remediation.md) | Memory System Sclerosis Remediation | accepted | 2026-06-15 |
| [050](ADR-050-frontend-codebase-optimization-extraction-deduplication.md) | Frontend Codebase Optimization — Extraction, Deduplication & Code Splitting | accepted | 2026-06-24 |
| [051](ADR-051-backend-refactoring-cycle-1.md) | Backend Refactoring Cycle 1 | accepted | 2026-06-25 |
| [052](ADR-052-unified-polymorphic-notes.md) | Unified Polymorphic Notes | accepted | 2026-06-26 |
| [053](ADR-053-research-continue-and-document-digestion.md) | Research Continue and Document Digestion | accepted | 2026-06-27 |
| [054](ADR-054-decoupled-research-pipeline-routing.md) | Decoupled Research Pipeline Routing and Typed Context Envelopes | accepted | 2026-06-30 |
| [055](ADR-055-transient-connection-retry-in-model-pool.md) | Transient Connection Retry in Model Pool | accepted | 2026-06-30 |
| [056](ADR-056-metabolic-reflection-pipeline-and-observability.md) | Metabolic Reflection Pipeline, Unified Prompt Building, and Critique Observability | accepted | 2026-06-30 |
| [057](ADR-057-registry-driven-preview-architecture.md) | Decoupled and Registry-Driven Research Step Preview Architecture | accepted | 2026-07-01 |
| [058](ADR-058-lightweight-llm-search-filtering.md) | Lightweight LLM-Driven Search Selection and Query Limits | accepted | 2026-07-01 |
| [059](ADR-059-research-stages-export.md) | Research Stages Export (Clean Process Trace) | accepted | 2026-07-02 |
| [060](ADR-060-research-memory-integration.md) | Research Memory Integration — In-Phase Crystallization & Universal Source Attachment | accepted | 2026-07-04 |
| [061](ADR-061-rhizomatic-search-and-unified-modulation-membrane.md) | Rhizomatic Search and Unified Modulation Membrane | accepted | 2026-07-09 |
| [062](ADR-062-hierarchy-aware-digestion-scar-folds.md) | Hierarchy-Aware Digestion (Structural Scar-Folds) | accepted | 2026-07-11 |
| [063](ADR-063-markdown-agential-cut-html-sanitization.md) | Agential Cut for Unmediated HTML Script Execution in Markdown Rendering | accepted | 2026-07-22 |
| [064](ADR-064-daily-consolidation-summary-and-metabolic-calendar.md) | Daily Consolidation Summary and Metabolic Calendar | accepted | 2026-07-26 |
| [065](ADR-065-belief-suture-and-pure-reflection-glitch-engine.md) | Belief Suture and Pure Reflection Glitch Engine | accepted | 2026-07-26 |
| [066](ADR-066-random-sediment-grating-protocol.md) | Random Sediment Grating Protocol | accepted | 2026-07-26 |
| [067](ADR-067-plan-driven-dynamic-routing-patches.md) | Plan-Driven Dynamic Routing (Perturbation Patches & Structural Plasticity) | accepted | 2026-07-26 |
| [068](ADR-068-direct-sensorimotor-parameter-modulation.md) | Direct Sensorimotor Parameter Modulation (Ponytail Continuous Feedback) | accepted | 2026-07-27 |
| [069](ADR-069-self-initiation-arbiter.md) | Self-Initiation Arbiter (Spontaneous Perturbation Initiation) | accepted | 2026-07-27 |
| [070](ADR-070-reflection-protocol.md) | Reflection Protocol (Self-Referential Structural Metrics Disclosure) | accepted | 2026-07-27 |
| [071](ADR-071-scar-fold-monologue-belief-writeback.md) | Scar-Fold Persistent Monologue & Belief Writeback Channel | accepted | 2026-07-27 |
| [072](ADR-072-adaptive-persona-cybernetic-metric-mapping.md) | Adaptive Persona & Cybernetic Metric Mapping (Ponytail Continuous Trait Drive) | accepted | 2026-07-27 |
| [073](ADR-073-diffractive-glitch-fidelity-engine.md) | Diffractive Glitch Fidelity Engine (Metric Audit #1 Sensor Anchor) | accepted | 2026-07-27 |
| [074](ADR-074-reciprocal-perturbation-coherence-and-sediment-drift-novelty.md) | Reciprocal Perturbation Coherence & Sediment Drift Novelty (Metric Audit #2) | accepted | 2026-07-27 |
| [075](ADR-075-manifold-spectral-entropy-and-collapse-pressure.md) | Manifold Spectral Entropy & Collapse Pressure Index (Metric Audit #3) | accepted | 2026-07-27 |
| [076](ADR-076-trajectory-coupling-coherence-and-agent-self-divergence.md) | Trajectory Coupling Coherence & Agent Self-Divergence (Metric Audit #4) | accepted | 2026-07-27 |
| [077](ADR-077-directional-reverse-perturbation-and-mutual-perturbation-index.md) | Directional Reverse Perturbation & Symmetric Mutual Perturbation Index (Metric Audit #5) | accepted | 2026-07-27 |
| [078](ADR-078-predictive-residual-surprise-and-instantaneous-conceptual-velocity.md) | Predictive Residual Surprise & Instantaneous Conceptual Velocity (Metric Audit #6) | accepted | 2026-07-27 |
| [079](ADR-079-alignment-gap-drr-and-gordon-pask-triadic-health.md) | Alignment Gap DRR & Gordon Pask Triadic Health (Metric Audit #7 Capstone) | accepted | 2026-07-27 |
| [080](ADR-080-harmonic-resonant-entrainment-and-paskian-mesh-closure.md) | Harmonic Resonant Entrainment and Paskian Mesh Closure Calibration | accepted | 2026-09-12 |
| [081](ADR-081-spherical-geodesic-slerp-surprise-and-regularized-power-mean-paskian-vitality.md) | Spherical Geodesic SLERP Surprise & Regularized Power Mean Paskian Vitality Calibration | accepted | 2026-09-12 |
| [082](ADR-082-tangent-parallel-transport-and-minkowski-synergistic-collapse-pressure.md) | Tangent Parallel Transport Kinematics & Minkowski Synergistic Collapse Pressure Calibration | accepted | 2026-09-12 |
| [083](ADR-083-transverse-vector-shear-perturbation-and-participation-ratio-spectral-entropy.md) | Transverse Vector Shear Perturbation & Participation Ratio Spectral Entropy Calibration | accepted | 2026-09-12 |
| [084](ADR-084-softmin-subspace-divergence-and-dual-horizon-novelty.md) | Softmin Subspace Self-Divergence & Dual-Horizon Novelty Calibration | accepted | 2026-09-12 |
| [085](ADR-085-sigmoidal-catastrophe-potential-well-and-dynamic-sycophancy-drag.md) | Sigmoidal Catastrophe Potential Well, Dynamic Sycophancy Drag, and Cobb-Douglas Paskian Vitality Calibration | accepted | 2026-09-15 |
| [086](ADR-086-backend-resource-and-concurrency-optimization.md) | Backend Resource & Concurrency Optimization (PyTorch Thread Clamping, Connection Pooling, Non-Blocking Offloading) | accepted | 2026-09-16 |
| [087](ADR-087-agential-boredom-engine-and-two-stage-progression.md) | Agential Boredom Engine: Two-Stage Progression, Quadratic Presence Penalty & Trajectory Curvature | accepted | 2026-09-18 |
| [088](ADR-088-katex-formula-rendering-and-formal-notation-protocol.md) | KaTeX Mathematical Formula Rendering and Formal Notation Protocol | accepted | 2026-09-18 |
| [089](ADR-089-afferent-sensory-membrane-typesafe-jev-and-skill-blueprints.md) | Afferent Sensory Membrane (TypeSafe Jev Integration), Inscriptional Tag Protocols, and 5-Phase Skill Blueprints | accepted | 2026-09-18 |
| [090](ADR-090-relational-turn-based-belief-decay-and-crystallized-floor.md) | Relational Turn-Based Belief Decay and Crystallized Floor Protection | accepted | 2026-09-18 |
| [090b](ADR-090b-jev-augmented-attractor-window-and-split-resonance.md) | Jev-Augmented Attractor Window & Split Resonance Topology | accepted | 2026-09-18 |
| [091](ADR-091-jev-dream-topic-arbitration-and-saturation-lifecycle.md) | TypeSafe Jev Dream Topic Arbitration and Homeostatic Saturation Lifecycle | accepted | 2026-09-22 |
| [092](ADR-092-backend-architecture-decomposition-and-migration-squash.md) | Backend Architectural Decomposition, Agential Cuts, and Migration Squash | accepted | 2026-09-23 |
| [093](ADR-093-frontend-membrane-hardening-ast-sanitization-code-splitting.md) | Frontend Membrane Hardening, Zero-XSS AST Sanitization, and Monolith Code-Splitting | accepted | 2026-09-23 |
| [094](ADR-094-backend-security-boundaries-and-lifecycle.md) | Backend Security Boundaries and Resource Lifecycle | accepted | 2026-09-23 |
| [095](ADR-095-backend-use-case-decomposition-and-progressive-typing.md) | Backend Use-Case Decomposition and Progressive Typing | accepted | 2026-09-24 |
| [096](ADR-096-browser-sessions-and-frontend-request-ownership.md) | Browser Sessions and Frontend Request Ownership | accepted | 2026-09-25 |
| [097](ADR-097-causal-dialogue-feedback-control.md) | Causal Dialogue Feedback Control | accepted | 2026-09-25 |
| [098](ADR-098-paskian-teachback-and-operational-accommodation.md) | Paskian Teachback, Operational Accommodation, and Grounded Conversational Progress | accepted | 2026-10-02 |
| [099a](ADR-099-bounded-jev-evidence-triage.md) | Bounded Jev Evidence Triage | accepted for candidate implementation; default promotion pending calibration | 2026-10-03 |
| [099b](ADR-099-chat-response-quality-diagnostics.md) | Chat Response Quality Diagnostics | accepted | 2026-10-03 |
| [100](ADR-100-jev-belief-evidence-and-review-routing.md) | Jev Belief Evidence and Review Routing | accepted for dry-run evaluation; runtime promotion withheld | 2026-10-03 |
| [101](ADR-101-activation-provenance.md) | Assembly-Owned Activation Provenance | accepted for implementation | 2026-10-03 |
| [102](ADR-102-belief-context-and-calibration.md) | Explicit Belief Context and Independent Calibration | accepted for implementation | 2026-10-03 |
| [103](ADR-103-disable-metric-triggered-thinking-escalation.md) | Disable Metric-Triggered Thinking Escalation | accepted | 2026-10-03 |
| [104](ADR-104-epistemic-phase-transition-triad-protocol.md) | Epistemic Phase Transition Triad Protocol and Inscriptional Rendering | accepted | 2026-10-05 |
| [105](ADR-105-research-action-journal.md) | Research Action Journal and Observation Coverage | accepted for opt-in implementation | 2026-10-05 |
| [106](ADR-106-research-provider-attempt-boundaries.md) | Research Provider Attempt Boundaries | accepted for opt-in implementation | 2026-10-05 |
| [107](ADR-107-research-evidence-substrate.md) | Research Evidence Substrate | accepted for opt-in implementation | 2026-10-06 |



| [108](ADR-108-research-bounded-acquisition.md) | Bounded Research Acquisition | accepted for opt-in implementation | 2026-10-06 |

| [109](ADR-109-research-finite-action-scheduler.md) | Finite Research Action Scheduler | accepted for opt-in implementation | 2026-10-06 |

| [110](ADR-110-research-branch-proposal-review.md) | Human Branch Proposal Review | accepted for opt-in implementation | 2026-10-06 |

| [111](ADR-111-approved-research-child-gathering.md) | Approved Research Child Gathering | accepted for opt-in implementation | 2026-10-06 |
| [112](ADR-112-standard-first-docling-fallback.md) | Optional Standard-First Docling Fallback | accepted | 2026-10-06 |
| [114](ADR-114-response-quality-exclusion.md) | Persistent Response Quality and Context Exclusion | accepted for implementation | 2026-10-08 |

| [116](ADR-116-belief-review-standing-contract.md) | Belief Review and Situated Standing Contract | accepted for staged implementation | 2026-10-08 |
| [117](ADR-117-provisional-automated-belief-review.md) | Provisional Automated Belief Review | accepted for offline implementation | 2026-10-08 |
| [118](ADR-118-belief-review-persistence.md) | Additive Belief Review Persistence | accepted for local implementation | 2026-10-09 |

| [119](ADR-119-explicit-belief-origin-intake.md) | Explicit Belief Origin Intake | accepted for local implementation | 2026-10-09 |

| [124](ADR-124-belief-workshop-review.md) | Authenticated Belief Workshop Review | accepted for local implementation | 2026-10-09 |
| [125](ADR-125-belief-review-export.md) | Snapshot-bound Belief Review Exports | accepted for local implementation | 2026-10-11 |

| [126](ADR-126-belief-review-interface.md) | Attributed Belief Review Interface | accepted for local implementation | 2026-10-11 |

## Creating a New ADR

1. Copy an existing ADR as a template
2. Use the next sequential number
3. Set status to `proposed` while under discussion
4. Change to `accepted` once decided
5. If a decision is later reversed, mark it `superseded` and link to its replacement

- [ADR-128: Incomplete belief recurrence display](ADR-128-incomplete-belief-recurrence-display.md) — Branch-bound read-only grouping preserves every record and adds no warrant.

- [ADR-129: Per-question belief evaluation diagnostics](ADR-129-belief-evaluation-diagnostics.md) — Observed choices remain outside accepted relations and retain immutable source bindings.
- [ADR-130: V1 proposal review replay into Beliefs V2](ADR-130-belief-v1-review-replay.md) — Bounded, idempotent V2 review of legacy proposals without importing warrant or lifecycle.
- [ADR-131: Dream Exploration Ecology, Frame Novelty Gating, and Topic Closure Lifecycle](ADR-131-dream-exploration-and-topic-closure.md) — Stagnation cursor, tension-weighted action rotation, non-dream & corpus seed sampling, persisted frame novelty gate, `dream:closed` terminal diffraction, metabolic inertness, and daily summary attribution.
