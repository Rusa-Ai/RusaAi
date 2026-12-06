# ADR 0001: Local-first modular platform

- **Status:** Accepted for implementation planning
- **Date:** 2026-12-07

## Context

The repository has a model blueprint and in-progress proposals for local inference, task persistence, workers, and A2A integration. Building a distributed platform before validating a local vertical slice increases operational complexity and hides critical failure modes.

The supplied Gemini 4 Carbon specification and technical whitepaper advocate adaptive test-time compute, PRM/ORM distinctions, deterministic orchestration around probabilistic reasoning, evidence-backed claims, bounded agent loops, and layered defenses. These are adopted as design ideas, not as verified claims about vendor implementation or benchmark performance.

## Decision

1. Deliver a local-first vertical slice before distributed deployment.
2. Keep gateway, policy, orchestrator, queue, worker, model runtime, retrieval, and evidence ledger independently testable.
3. Use durable task state and idempotent side-effect boundaries.
4. Require least-privilege tool grants and isolated execution.
5. Treat retrieved content and tool output as untrusted data.
6. Require independent verification and human approval for consequential actions.
7. Evaluate PRM, MCTS, and other test-time search methods against simpler baselines before adoption.
8. Keep the model backend replaceable; do not claim a proprietary foundation model until one exists and is evaluated.

## Consequences

- Initial development is simpler to operate and debug.
- Single-node SQLite is acceptable for the first local prototype, but not assumed adequate for every production topology.
- Distributed scaling is deferred until measured load and availability requirements justify it.
- Feature work must preserve task contracts, evidence provenance, policy checks, and rollback paths.

## Rejected alternatives

- **Train a frontier-scale model from scratch immediately:** rejected because compute, data, training pipeline, and evaluation evidence are not established.
- **Start with a distributed microservice fleet:** rejected because the local execution and recovery path is not yet proven.
- **Trust model confidence as a verifier:** rejected because model self-assessment is not independent evidence.
