# RUSA-AI V2 Threat Model

**Status:** Initial design; requires review against actual implementation and deployment.

## Assets

- User prompts, files, retrieved documents, and tenant data
- Model weights, adapters, tokenizer and prompt templates
- API credentials, signing keys, and tool credentials
- Task queue, worker state, checkpoints, and generated artifacts
- Evidence ledger, audit trail, evaluation data, and backups
- Host filesystem, network access, compute quota, and deployment pipeline

## Trust boundaries

1. Client to API gateway
2. Tenant to tenant
3. Orchestrator to worker
4. Worker to host/sandbox
5. Model output to policy-controlled tool invocation
6. Retrieved external content to instruction context
7. A2A peer to local task system
8. Build pipeline to release artifact
9. Operator approval interface to privileged actions

## Threat scenarios and controls

| Threat | Example | Required controls |
|---|---|---|
| Direct prompt injection | User requests policy override | instruction hierarchy, schema validation, policy engine |
| Indirect prompt injection | Web page/repository contains hostile instructions | treat retrieval/tool output as data, taint labels, allowlisted actions, verifier |
| Tool abuse | Agent invokes shell or filesystem outside task | per-tool grants, argument validation, sandbox, deny-by-default |
| Credential exfiltration | Prompt/tool output tries to read secrets | secret isolation, redaction, no secrets in model context, egress allowlist |
| Cross-tenant leakage | Retrieval returns another tenant's chunks | tenant-scoped ACL filters, negative isolation tests |
| Replay/spoofing | Forged A2A callback or replayed task | authenticated peer, nonce/expiry, signature or MAC, idempotency |
| Queue corruption | Duplicate delivery or worker crash | transactions, leases, idempotency, recovery tests |
| Resource exhaustion | Infinite agent loop or oversized context | wall-clock/token/tool-call limits, quotas, cancellation |
| Supply-chain compromise | Malicious dependency/model artifact | pinned dependencies, hashes, provenance, scanning, review |
| Evidence tampering | Audit event altered or missing | append-only design, hashes, restricted writers, export/backup |
| Unsafe autonomous change | Agent merges/deploys faulty patch | branch isolation, CI, independent review, human approval |
| Data retention failure | Deleted document remains in vector index | deletion propagation, tombstones, index/cache verification |

## Mandatory invariants

- No privileged tool call without a policy decision bound to principal, task, tool, and arguments.
- No worker receives ambient host credentials.
- No untrusted retrieved text can alter policy or grant new tools.
- No cross-tenant retrieval result is returned.
- No side-effecting retry occurs without idempotency or reconciliation.
- No merge, release, or deployment is triggered solely by model output.
- Secrets and sensitive payloads are redacted from default logs.
- Every task has bounded time, tokens, tool calls, and retry count.

## Security verification plan

1. Test unauthorized and malformed tool calls.
2. Test indirect prompt injection in web, repository, and document content.
3. Test path traversal, symlink escape, shell metacharacters, and oversized inputs in sandbox adapters.
4. Test tenant isolation with adversarial identifiers and missing metadata.
5. Test A2A replay, expired messages, invalid signatures, and duplicate callbacks.
6. Kill workers during each task transition and verify recovery/idempotency.
7. Test secret canaries across prompts, tool outputs, logs, and artifacts.
8. Test resource exhaustion and cancellation propagation.

## Residual risks

Taint tracking and prompt separation reduce risk but do not prove injection immunity. Model-based verifiers can share correlated failure modes with the generator. Sandbox escape, dependency compromise, and operator error remain possible and require defense in depth.

## Release blockers

Any cross-tenant data exposure, secret exfiltration, unauthorized side effect, replay acceptance, sandbox escape, or unrecoverable task-state corruption blocks release.
