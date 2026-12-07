# RUSA-AI A2A Canonical Interoperability Contract v1

**Status:** Proposed; not yet adopted by runtime implementations  
**Wire version:** `1.1`  
**Date:** 2026-12-07

## 1. Purpose and scope

This document defines a single interoperable message envelope for RUSA-AI task commands and task lifecycle events. It addresses the current divergence between:

- `schemas/a2a/task-envelope.schema.json` used by the local task ingress / Copilot issue handoff; and
- `integrations/a2a_callback/callback-envelope.schema.json` used by the callback inbox.

Both existing schemas identify themselves as protocol `1.0`, but they have different type vocabularies, required fields, identifier constraints, and payload shapes. They must not be treated as interchangeable.

This proposal is a contract only. It does not change either v1.0 implementation, start Copilot, enable public ingress, or authorize execution of arbitrary code.

## 2. Compatibility rule

- Existing v1.0 task and callback envelopes remain **legacy wire formats**.
- A v1.0 message must be validated against its own legacy schema and explicitly normalized by an adapter.
- A v1.0 task envelope must never be accepted by a callback-event parser merely because both say `protocol_version: "1.0"`.
- New interoperable messages use `protocol_version: "1.1"` and the canonical schema in `schemas/a2a/canonical-message-v1.schema.json`.
- Do not silently mutate or reinterpret stored v1.0 messages. Preserve the original raw body and record the normalized representation separately.

## 3. Canonical envelope

Every v1.1 message contains:

| Field | Rule |
|---|---|
| `protocol_version` | Exactly `1.1`. |
| `message_id` | UUID; idempotency key for this exact message. |
| `task_id` | UUID; stable identity of the task across all commands and events. |
| `type` | A command or lifecycle event from the schema enum. |
| `from`, `to` | Explicit agent identity and role; unknown roles are rejected. |
| `created_at` | RFC 3339 date-time with timezone. |
| `sequence` | Non-negative integer assigned by the authoritative task/event store. |
| `payload` | Type-specific object; unknown fields are rejected. |

The canonical schema intentionally separates the envelope from its type-specific payload. A command is not an event, and a terminal result is not a new task command.

## 4. Message types

### Commands

- `task.create`: request creation of one task. Its payload contains objective, acceptance criteria, repository, base branch, work branch, and policy.
- `task.cancel`: request cancellation. Cancellation is a request, not proof that a running task stopped.

### Lifecycle events

- `task.accepted`: receiver accepted the task and assigned it to a queue/worker.
- `task.progress`: non-terminal progress update.
- `task.status`: authoritative state snapshot.
- `task.blocked`: task cannot progress without an external condition or human decision.
- `task.review`: work is ready for human review; it is not equivalent to approval.
- `task.completed`: successful terminal result with evidence.
- `task.failed`: terminal failure with a bounded error object.

A receiver must reject unknown message types. A sender must not emit `task.completed` until its completion criteria and required evidence have been satisfied.

## 5. Identity, ordering, and idempotency

1. `task_id` is stable for the task's entire lifecycle.
2. `message_id` is unique per message and is the replay/idempotency key.
3. Re-delivery of the same `message_id` with byte-identical canonical content returns the original acceptance/result and must not repeat side effects.
4. Reuse of a `message_id` with different canonical content returns a conflict.
5. `sequence` is monotonically increasing per task, allocated transactionally by the authoritative store. A receiver must reject stale or conflicting sequence numbers; gaps may be buffered or cause a retry according to the transport adapter, but must never silently reorder events.
6. A duplicate `task.create` with the same `task_id` and same normalized task contract is idempotent. The same `task_id` with a different contract is a conflict.
7. Timestamps are audit metadata, not a substitute for sequence ordering.

## 6. Lifecycle and local queue mapping

The existing SQLite queue has these persisted states: `QUEUED`, `RUNNING`, `COMPLETED`, `FAILED`, and `CANCELLED`. Keep those as the queue's storage states.

Recommended mapping:

| Queue state / action | A2A message |
|---|---|
| New task accepted and persisted as `QUEUED` | `task.accepted` |
| Worker claims task as `RUNNING` | `task.status` |
| Worker reports non-terminal work | `task.progress` |
| Work requires human intervention | `task.blocked` or `task.review` (does not change queue state unless a separate state migration is approved) |
| Queue reaches `COMPLETED` | `task.completed` |
| Queue reaches `FAILED` | `task.failed` |
| Queue reaches `CANCELLED` | Emit a cancellation/status event; do not claim cancellation until the queue confirms it. |

This mapping is a proposed adapter contract. It does not add new queue states such as `BLOCKED` or `REVIEW`.

## 7. Authentication and transport

Authentication is transport metadata, not part of the JSON envelope.

For the current local HTTP adapters:
- Sign the exact raw request bytes with HMAC-SHA256 over `timestamp + "." + raw_body`.
- Enforce a bounded timestamp freshness window and constant-time signature comparison.
- Reject redirects.
- Enforce a body-size limit and reject ambiguous framing such as unsupported `Transfer-Encoding`.
- Apply message idempotency and conflict detection in durable storage.
- Keep ingress bound to loopback unless a separately reviewed TLS/authenticated gateway is deployed.

The existing task ingress and callback inbox use separate environment variables/secrets. A future key registry may add a key identifier and rotation, but that is outside this v1 proposal. Never put secrets in the envelope, repository, issue body, or task payload.

## 8. Evidence and result contract

A completed event carries a `result` object and an `evidence` array. Evidence entries identify a kind and URI, and may include a commit SHA and a short description. Evidence must point to retrievable artifacts or logs; a free-form assertion such as "tests passed" is not sufficient by itself.

Allowed evidence kinds in this proposal: `commit`, `pull_request`, `test_log`, `build_log`, `artifact`, and `review`.

A receiver stores evidence as supplied but must not treat an unverified URI as proof. Evidence verification is a separate gate.

## 9. Policy and human approval

A task policy may list allowed actions, prohibited actions, and actions requiring human approval. The policy is not an authorization grant by itself. Each adapter and tool must independently enforce its own least-privilege policy.

The following operations remain approval-gated:
- merge;
- deploy;
- release;
- secret changes;
- permission changes;
- destructive actions.

No A2A payload may authorize general shell execution, arbitrary network access, credential retrieval, or changes to protected branches.

## 10. Legacy adapter requirements

Before integrating the current PR branches:

1. Implement a v1.0 task-envelope adapter that validates the existing task schema and normalizes to the canonical task model.
2. Implement a v1.0 callback-envelope adapter that validates the existing callback schema and normalizes to canonical lifecycle events.
3. Preserve original envelope bytes, source protocol version, and source message ID in the evidence/audit record.
4. Reject unknown roles, event types, duplicate JSON keys, malformed timestamps, and invalid identifiers.
5. Enforce canonical idempotency after normalization without losing the original source message identity.
6. Add contract tests for valid, invalid, duplicate, conflicting, stale-sequence, and round-trip cases.

## 11. Required acceptance tests

The interoperability implementation is not ready until tests prove:

- v1.0 task command → normalized canonical task → durable queue acceptance;
- v1.0 callback event → normalized canonical event → authenticated callback storage;
- canonical `task.create` and `task.completed` validate against the v1.1 schema;
- unknown message type, role, field, duplicate JSON key, invalid UUID, and timezone-less timestamp are rejected;
- exact duplicate message delivery is idempotent;
- same message ID with altered content conflicts;
- task sequence ordering is enforced;
- `COMPLETED`, `FAILED`, and `CANCELLED` are terminal in the queue mapping;
- human approval is not bypassed by policy text in an incoming payload.

## 12. Non-goals and limitations

This proposal does not establish a live ChatGPT ↔ Copilot handshake, a hosted endpoint, OAuth, TLS termination, multi-tenant isolation, key rotation, a public gateway, autonomous code execution, or model training/inference capability. Those require separate implementation and acceptance evidence.
