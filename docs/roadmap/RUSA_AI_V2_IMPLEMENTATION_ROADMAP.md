# RUSA-AI V2 Implementation Roadmap

**Status:** Proposed backlog. Phases are gated by evidence, not calendar promises.

## P0 — Baseline and dependency reconciliation

- Record default branch SHA and complete tree inventory.
- Inspect PRs and branch diffs for local inference, queue, worker, A2A, and precision engine.
- Build a dependency graph and detect duplicate ownership/contracts.
- Inspect CI workflows and actual latest run results.
- Produce ADRs for incompatible interfaces.
- **Exit:** reviewed integration map, reproducible baseline, no unreviewed overwrite of existing work.

## P1 — Local inference vertical slice

- Define model adapter protocol and model identity/version manifest.
- Support one documented backend and one small test model.
- Implement timeout, cancellation, streaming contract, health check, and resource limits.
- Add deterministic mock backend for tests.
- **Exit:** local request-response test, timeout test, cancellation test, version provenance.

## P2 — Durable orchestrator and worker

- Define versioned task envelope and state machine.
- Implement transactional enqueue/claim/lease/heartbeat/complete/fail/cancel.
- Add idempotency keys, bounded retries, dead-letter/quarantine state.
- Implement worker shutdown and crash recovery.
- **Exit:** crash injection and duplicate delivery suite passes without duplicate side effects.

## P3 — Precision and evidence

- Implement JSON Schema for claims envelope.
- Add evidence references and status enum validation.
- Reject unsupported execution claims and malformed references.
- Record concise decision summaries, not private chain-of-thought.
- **Exit:** grounded/unanswerable/false-premise test suite reports defined metrics.

## P4 — Reasoning controller

- Add T1/T2/T3 policy tiers with budgets and stop conditions.
- Implement planner/verifier interface with independent checks.
- Compare plan-and-verify to one-pass baseline.
- Keep beam/MCTS/PRM behind experimental flags.
- **Exit:** held-out benchmark shows improvement with acceptable latency/cost and no safety regression.

## P5 — RAG and memory

- Implement authorized ingestion, provenance, chunk metadata, lexical/vector retrieval, reranking.
- Enforce source ACL and tenant filters at retrieval boundary.
- Implement deletion propagation to chunks, vectors, caches, and derived summaries.
- **Exit:** citation-span and tenant-isolation suites pass.

## P6 — MCP/A2A integration

- Register tools with explicit JSON Schema, permission, timeout, quota, and audit policy.
- Authenticate A2A peers; bind callbacks to task, nonce, expiry, and correlation ID.
- Test replay, duplicate, malformed, expired, and unauthorized calls.
- **Exit:** protocol and security suite passes.

## P7 — Autonomous engineering

- Create per-task worktree/branch and isolated build environment.
- Run tests and static/security checks in sandbox.
- Require independent review and human approval before merge/release.
- Store patch, test logs, and artifact hashes in evidence ledger.
- **Exit:** adversarial and regression tests pass; no autonomous merge/deploy.

## P8 — Training and reward models

- Establish dataset governance, consent/license provenance, deduplication, PII controls.
- Build reproducible SFT pipeline before preference optimization.
- Train/evaluate ORM baseline; add PRM only with step labels and reward-hacking tests.
- Track compute, seeds, checkpoints, and evaluation artifacts.
- **Exit:** held-out capability gain with no unacceptable safety or regression cost.

## P9 — Production certification

- Define SLOs from actual workload and hardware.
- Complete threat model, penetration testing, backup/restore, disaster recovery, incident runbooks.
- Verify dependency/model provenance and release rollback.
- Conduct independent review and explicit operator approval.
- **Exit:** all mandatory gates pass; deployment is a separate approved action.

## Critical dependency order

`P0 -> P1 -> P2 -> P3 -> P4`

RAG and interoperability can proceed after their contracts are stable, but must not bypass identity, policy, evidence, or task-state controls. Autonomous engineering depends on P2, P3, P4, and sandbox/security controls. Training/PRM depends on data governance and evaluation maturity.

## Stop conditions

Stop promotion if there is a cross-tenant leak, secret exposure, unauthorized side effect, replay acceptance, sandbox escape, unrecoverable queue state, unbounded execution, or an evaluation regression in a mandatory safety metric.
