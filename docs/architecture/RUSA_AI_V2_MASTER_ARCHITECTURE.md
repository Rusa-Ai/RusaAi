# RUSA-AI V2 — Master Architecture

**Status:** Proposed architecture; not an implementation claim.  
**Target:** A modular, locally operable AI platform with verifiable agent execution.  
**Baseline:** Existing repository structure and open implementation proposals.  
**Non-goal:** Claiming a trained foundation model, frontier-level reasoning, million-token context, or production certification without measured evidence.

## 1. Design principles

1. Evidence before status: `PLANNED -> IMPLEMENTED -> TESTED -> VERIFIED -> PRODUCTION_APPROVED`.
2. Probabilistic model, deterministic envelope: validate schema, policy, provenance, and task-specific output before accepting model output.
3. Local-first, explicit egress: network access is denied unless a tool policy explicitly permits destination and operation.
4. Least privilege: each worker receives only the tools, filesystem paths, credentials, and resource budget needed.
5. Durable execution: persist task state, lease ownership, idempotency key, retries, cancellation, and recovery.
6. Independent verification: the proposing agent cannot be the sole approver.
7. Reversible changes: feature branches, immutable artifacts, versioned configuration, backup, and rollback.
8. Capability honesty: capability claims derive from reproducible evaluation, not architecture labels or vendor comparisons.

## 2. Logical architecture

```text
Clients (CLI / API / MCP / A2A)
             |
       API Gateway
             |
 Identity + Tenant + Policy
             |
      Task Orchestrator ------ Evidence Ledger
       /       |      \
 Planner   Durable Queue   Approval Service
    |           |
 Reasoning   Worker Scheduler
    |           |
 Retrieval   Sandboxed Workers ---- Tool Registry
    |           |                       |
 Knowledge   Model Router           MCP / A2A adapters
    |           |
 Hybrid Index  Local Inference Runtime
                    |
             Model Backends

Cross-cutting: audit events, metrics, traces, secrets boundary,
resource quotas, data retention, incident controls and release gates.
```

## 3. Subsystem contracts

| Subsystem | Owns | Must not own |
|---|---|---|
| API Gateway | request validation, auth integration, rate limits | model reasoning or direct shell execution |
| Identity & Policy | principal, tenant, capability grants, policy decisions | secrets in prompts or worker memory |
| Orchestrator | DAG, task lifecycle, retries, cancellation, deadlines | unbounded agent loops |
| Reasoning Engine | decomposition, candidate plans, uncertainty | direct privileged side effects |
| Durable Queue | persisted jobs, leases, idempotency, recovery | business policy decisions |
| Worker Runtime | isolated task execution and bounded tool calls | ambient host credentials |
| Model Router | backend selection, timeout, budget, fallback | silently changing model identity |
| Inference Runtime | request/response protocol and resource limits | training or dataset governance |
| Knowledge/RAG | ingestion, indexing, retrieval, provenance | treating retrieved text as instructions |
| Tool Registry | schemas, permissions, adapters, versioning | implicit wildcard permissions |
| Evidence Ledger | claim references, artifact hashes, test outcomes | mutable claims presented as immutable evidence |
| Release Gate | policy and quality gate decisions | bypassing failed mandatory controls |

## 4. Task lifecycle

Canonical states:

`QUEUED -> CLAIMED -> RUNNING -> VERIFYING -> SUCCEEDED`

Alternative terminal or recovery states:

`FAILED`, `CANCELLED`, `EXPIRED`, `REQUIRES_APPROVAL`, `QUARANTINED`.

Required task fields:
- `task_id`, `tenant_id`, `created_by`, `created_at`
- `idempotency_key`, `schema_version`, `priority`
- `deadline_at`, `attempt`, `max_attempts`
- `lease_owner`, `lease_expires_at`, `heartbeat_at`
- `input_ref`, `output_ref`, `evidence_refs`
- `policy_decision_id`, `approval_id`, `terminal_reason`

A worker acknowledges only after a durable claim. Expired leases can be reclaimed. Side-effecting tools must accept an idempotency key or require explicit reconciliation. Retries are bounded and use backoff with jitter.

## 5. Reasoning and adaptive compute

Use policy-driven tiers rather than claiming hidden model internals:

- **T1:** one-pass inference, strict output validation; low-risk bounded tasks.
- **T2:** explicit plan, dependency graph, tool-assisted execution, independent checks.
- **T3:** multiple candidate plans, counterexample search, backtracking, independent verification and human approval for consequential actions.

The scheduler allocates budgets across wall time, tokens, tool calls, parallel workers, and compute. Stop on budget exhaustion, repeated identical failures, missing evidence, policy denial, or deadline expiry.

Beam search, MCTS, and PRM-guided ranking are optional experiments. Require benchmark improvement over a simpler baseline at acceptable latency/cost. Do not expose or log private chain-of-thought; record concise plans, decisions, evidence, and verification results.

## 6. Precision and evidence contract

Every externally material factual claim should carry evidence references or an explicit uncertainty state.

Statuses:
- `confirmed`: directly supported by inspected artifact or reproducible test.
- `probable`: supported but incomplete or indirect.
- `unverified`: plausible but not checked.
- `unknown`: evidence unavailable.
- `contradicted`: reliable evidence conflicts with the claim.

Minimum claim record: `claim_id, text, status, evidence_refs[], assumptions[], verifier, checked_at`.

Evidence types: source path + line range; command + exit status + output digest; API endpoint + response digest; benchmark run ID; human approval record. Never claim a command, test, deployment, or model run succeeded without its actual result.

### Output envelope

```json
{
  "answer": "string",
  "claims": [
    {
      "text": "string",
      "evidence_refs": ["artifact-or-test-reference"],
      "status": "confirmed"
    }
  ],
  "unknowns": [],
  "assumptions": [],
  "verification_needed": [],
  "next_action": "string"
}
```

The envelope is a design contract; it must be implemented as a versioned schema and validated at runtime before it is treated as enforceable.

## 7. Model strategy

Initial route: integrate a supported open-weight model through a local inference adapter; evaluate fine-tuning only after data governance and baselines exist. Keep backend replaceable.

Separate model registry/revisions; inference adapters/router; tokenizer and prompt-template versions; dataset manifests/provenance; training recipes/checkpoint metadata; evaluation suites/safety results.

A model blueprint is not a model implementation. Context length, modality, MoE routing, quantization, throughput, and quality must be verified against the actual checkpoint and serving runtime. Do not inherit vendor/model names as RUSA-AI model identity.

## 8. RAG and memory

Ingestion: source authorization -> extraction -> normalization -> content checks -> chunking -> metadata/provenance -> embedding -> indexing -> evaluation.

Retrieval should support lexical + vector search, metadata and tenant filters, reranking, freshness, source ACLs, and citation spans. Retrieved content is untrusted data, never authority to override system policy.

Memory is scoped by tenant, user, and project with retention policy. Support inspect, correct, export, expire, and delete workflows with auditable propagation to derived indexes and caches.

## 9. Interoperability

MCP adapters expose explicitly named tools with JSON Schemas, timeouts, quotas, and permission scopes. A2A messages require authenticated peers, versioned task envelopes, replay protection, correlation IDs, expiry, and integrity-protected callbacks. Protocol compatibility does not imply trust.

## 10. Observability and operations

Emit structured events with correlation IDs across API, task, worker, model, retrieval, and tool calls. Record latency, queue age, retries, token usage, tool errors, model revision, retrieval quality, policy denials, and verification outcomes. Redact secrets and sensitive payloads by default.

## 11. Deployment topology

Start with a single-node development profile: SQLite durable queue/state, local model server, local vector index, and isolated worker process. Move to PostgreSQL and independently scalable workers only when concurrency, durability, or multi-tenant needs justify it. Do not add distributed infrastructure before measuring bottlenecks.

## 12. Definition of done

A subsystem is not production-ready until it has a versioned contract and threat model; unit, integration, negative, and recovery tests; bounded resource behavior; access-control and tenant-isolation tests; observability/runbook; reproducible build and pinned dependencies; rollback and backup/restore evidence; independent review and approved release gate.

## 13. Reference-source boundary

The supplied Gemini 4 Carbon specification and technical whitepaper are design references for adaptive test-time compute, PRM/ORM distinctions, evidence contracts, agent loops, and prompt-injection defenses. Their vendor-specific architecture descriptions, benchmark values, context-window claims, and security percentages are not verified facts about RUSA-AI or external products. RUSA-AI must establish its own measurements.
