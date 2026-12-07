# P0 Repository Audit — RUSA-AI

**Audit date:** 2026-12-07  
**Repository:** `Rusa-Ai/RusaAi`  
**Scope:** Read-only inspection of `main`, open PR metadata and diffs, selected source files, and recorded GitHub Actions runs. No repository runtime was executed from this audit session.

## 1. Executive result

**Disposition: HOLD implementation integration; proceed with controlled hardening on isolated branches.**

The repository contains several useful, separately developed building blocks, but the default branch is not yet a runnable RUSA-AI platform. The local inference, durable queue, worker, and A2A queue bridge exist in open, stacked pull requests rather than in `main`. The PRs describe a coherent local-first direction, but their dependency chain and security boundaries must be reconciled before integration.

## 2. Default-branch baseline

Observed on `main`:

- Root README is only `# RusaAi`.
- Top-level entries include `.github/`, `.vscode/`, `docs/`, `llm-project/`, and `schemas/`.
- The model blueprint is declarative only. Its default project status is `PLANNED`; it does not implement training or inference.
- The blueprint defaults include a one-million-token context window and large MoE dimensions. These are configuration claims, not measured capabilities or evidence of a trained model.
- No production runtime or end-to-end platform is established by the inspected default-branch source.

## 3. Open PR dependency map

| PR | Scope | Base | Audit observation |
|---|---|---|---|
| #11 | A2A callback + Copilot adapter | `main` | Broad diff includes callback and adapter code. |
| #12 | A2A callback inbox | `feature/a2a-copilot-adapter-v1` | Same head SHA as #11; appears to be the callback-only stacked diff. Avoid merging both against incompatible bases. |
| #13 | Precision Engine setup docs + MCP config | `main` | Runtime source is described as a separate ZIP, not embedded in this PR. |
| #14 | Local autonomous platform baseline | `main` | Initial config/contracts/CI baseline; overlaps conceptually with newer architecture docs. |
| #15 | GitHub connector operating contract | `main` | Documentation only. |
| #16 | Model blueprint validation | `main` | Useful schema validation; no training, weights, tokenizer, or inference implementation. |
| #17 | Local inference client | `main` | Standalone loopback-only OpenAI-compatible client. |
| #18 | SQLite durable queue | `main` | Durable local task-state and lease foundation. |
| #19 | Local model worker | PR #18 branch | Stacked on queue; expects PR #17 runtime when retargeted/integrated. |
| #20 | Signed A2A-to-queue bridge | PR #19 branch | Stacked on worker; planning-only, no arbitrary execution. |
| #21 | V2 architecture and engineering gates | `main` | Draft documentation PR; not merged. |

### Recommended integration order

1. For a staged A2A route, review #4 first, then #12, then #24; #11 is the combined alternative and should not be merged in addition to #4/#12.
2. Keep #11 and #12 open until a maintainer explicitly selects the staged or combined route; do not close either automatically.
3. Merge/rebase #17 and #18 independently after review and CI confirmation.
4. Retarget #19 onto the integrated base containing #17 and #18; rerun full CI.
5. Retarget #20 onto the integrated base containing #17–#19; rerun full CI.
6. Integrate callback delivery only after defining a single canonical A2A envelope and task/result lifecycle.
7. Treat #13's external ZIP as an unverified external artifact until it is reproducibly included, hashed, licensed, and tested from repository source.

Do not merge all open PRs in creation order. Their base branches encode dependencies and overlapping changes.

## 4. CI evidence observed

GitHub Actions run metadata was fetched and showed the following runs completed successfully:

| PR | Run | Result | Tested head |
|---|---:|---|---|
| #17 | 42148447884 | success | `78d74f20b79927b77d56e23418bd7c8d582ff5c7` |
| #18 | 42151105515 | success | `c6b8e379fb1e29384408d68501773b517f3641e1` |
| #19 | 42152523290 | success | `9b25049abec57d268a521a09826b6eed3cb372de` |
| #20 | 42152260798 | success | `a933d68a6a4dca71489c087043788ef2d458dbea` |

These are branch-specific CI results, not proof of live model inference, target-machine reliability, or a production deployment. PR #21 had no status entries in the status endpoint at audit time. This audit did not independently rerun these workflows.

## 5. High-priority findings

### P0-A — Redirects can escape the loopback trust boundary

**Severity: High; integration blocker.**

The local inference client validates that its configured initial URL is loopback, but its original default `urllib.request.urlopen` path used standard redirect handling. The queue A2A sender similarly validated the initial endpoint before calling `urlopen`. The callback sender in #11/#12 was weaker: it accepted arbitrary endpoint URLs and also used `urlopen` without a redirect restriction.

A loopback endpoint that returns a redirect may therefore cause a request to be followed to a non-loopback destination. Depending on redirect status and client behavior, request content may be disclosed or the trust boundary bypassed.

**Remediation implemented on isolated draft branches:** #22 blocks redirects in local inference; #23 blocks redirects in the queue A2A sender; #24 additionally restricts the callback sender to plain HTTP loopback base URLs and blocks redirects. Regression tests cover redirect responses (302 for inference; 301/302/307/308 for both A2A senders) and verify the redirect target is not requested. All three corresponding GitHub Actions workflows passed. The PRs remain draft and unmerged; independent review and dependency-aware integration are still required.

### P0-B — A2A callback implementations and schemas are fragmented

**Severity: High; integration blocker.**

#11/#12 introduce an authenticated callback inbox under `integrations/a2a_callback/`. #20 introduces a separate signed task-ingress protocol under `llm-project/orchestrator/`. The task schema in `schemas/a2a/task-envelope.schema.json` lists several lifecycle event types, while the #20 ingress validator accepts only `task.create`. The callback schema defines `task.accepted`, `task.progress`, `task.completed`, and `task.failed`. The callback schema also allows general string IDs while the task ingress requires UUIDs. Finally, callback schema types `result` as an object and `evidence` as an array, but the callback runtime validator accepts either an object or array for either field. These differences may be intentional across directions, but no single canonical lifecycle contract currently explains them.

**Required remediation:** define one versioned envelope and lifecycle contract first, including task/result identifiers, sender/recipient roles, event types, strict field types, idempotency scope, authentication, expiry, and error semantics. Keep direction-specific adapters, but validate them against shared contract fixtures.

### P0-C — PR #11 and #12 need explicit branch disposition

**Severity: Medium; merge-order blocker.**

Both PRs point to the same head commit SHA (`b1b6a7b052ae0c22f33755ec9c1d98348fb5cf2a`), while #11 targets `main` and #12 targets `feature/a2a-copilot-adapter-v1`. Their file lists overlap on callback receiver, sender, schema, tests, and workflow. Merging both without understanding the intended stacked history risks duplicate/conflicting integration.

**Required remediation:** identify whether #11 is the combined adapter+callback PR and #12 is the callback-only child diff; retain one deliberate merge path and close/supersede the redundant review path only after maintainer confirmation.

### P0-D — Runtime, queue, and worker are not yet a verified integrated system

**Severity: High; release blocker.**

#17, #18, #19, and #20 have separate successful CI runs on different commits/branches. The PR descriptions explicitly leave live model inference, target-machine process supervision, and external A2A handshake unverified. The worker and bridge are intentionally restricted to registered planning/model handlers; they do not provide safe autonomous code execution.

**Required remediation:** after dependency-ordered integration, run a single combined CI suite, then perform local acceptance tests with a real installed model server, process restart, queue recovery, lease expiry, duplicate delivery, and authenticated task/result round trip.

### P0-E — Model blueprint values must remain aspirational until measured

**Severity: Medium; model-readiness blocker.**

The default blueprint contains large architectural values, including a one-million-token context setting, but the inspected source does not establish weights, tokenizer, training corpus, training pipeline, inference backend, or benchmark evidence. PR #16 improves structural validation but does not validate hardware feasibility or model quality.

**Required remediation:** keep status as `PLANNED`; separate desired architecture from implemented configuration; require reproducible parameter-count, memory, throughput, quality, and safety measurements before making capability claims.

## 6. Implementation gates

### Gate P0 — Repository and dependency integrity
- [x] Inventory default-branch top-level structure and inspect key model blueprint.
- [x] Inventory open PRs #11–#21 and their base/head relationships.
- [x] Inspect file-level diffs for #11–#20.
- [x] Verify recorded CI run metadata for #17–#20.
- [ ] Resolve #11/#12 canonical merge path.
- [ ] Reconcile all PR branches against a single integration plan.

### Gate P1 — Security hardening
- [x] Disable HTTP redirects in local inference and A2A sender on isolated branches (PR #22 and PR #23).
- [x] Add redirect regression tests; both CI workflows passed on their PR head commits.
- [ ] Audit A2A timestamp skew, HMAC key handling, duplicate delivery, and error leakage.
- [ ] Verify queue file permissions, backup/recovery, and multi-process behavior on target hardware.

### Gate P2 — Integrated runtime acceptance
- [ ] Integrate #17–#20 in dependency order.
- [ ] Run combined unit/contract/security tests on the final integration branch.
- [ ] Run local model health and real inference smoke test.
- [ ] Test worker restart, heartbeat loss, lease reclaim, cancellation, and result persistence.
- [ ] Test signed A2A ingress through persisted planning result and authenticated result retrieval.

### Gate P3 — Autonomous engineering boundary
- [ ] Add sandboxed executor with filesystem/process/network policy.
- [ ] Add independent diff verifier and test runner.
- [ ] Keep merge, deploy, release, secret, permission, and destructive operations behind explicit human approval.
- [ ] Do not enable general shell execution from A2A payloads.

## 7. Audit limitations

- Source was inspected through GitHub file and PR APIs; no local repository checkout was available in this audit.
- No Python unit tests were executed by this audit session.
- CI conclusions are based on GitHub Actions run metadata and the PRs' declared test scopes, not an independent rerun.
- No live model endpoint, GPU, local MCP host, Copilot account, or production environment was accessed.
- Findings are limited to inspected files and diffs; this is not a complete penetration test or formal security certification.

## 8. P0-A remediation evidence

- PR #22: [runtime redirect hardening](https://github.com/Rusa-Ai/RusaAi/pull/22), head `bb41e03ab1621e0765d8d591f5bdb24d2e5d7647`.
- Runtime CI run [47700956316](https://github.com/Rusa-Ai/RusaAi/actions/runs/47700956316): completed successfully; compile and local runtime unit-test steps passed.
- PR #23: [queue A2A sender redirect hardening](https://github.com/Rusa-Ai/RusaAi/pull/23), head `77e47be452a22ad8a930919568b859fa54e42f57`.
- Worker/A2A CI run [47700959635](https://github.com/Rusa-Ai/RusaAi/actions/runs/47700959635): completed successfully; compile, durable queue, worker, and A2A ingress/sender test steps passed.
- PR #24: [callback sender loopback and redirect hardening](https://github.com/Rusa-Ai/RusaAi/pull/24), head `7589dfebe78ca5a247ef36f7ee7e944099db0427`.
- Callback CI run [47701129800](https://github.com/Rusa-Ai/RusaAi/actions/runs/47701129800): completed successfully; callback unit tests and compile steps passed.
- All three remediation PRs remain draft and unmerged; #22 is stacked on #17, #23 on #20, and #24 on the callback branch shared by #11/#12.

## 9. Checkpoint

- **Completed:** P0 repository inventory, PR dependency map, selected source inspection, CI metadata verification, audit report, and P0-A redirect/endpoint hardening with passing CI on three isolated branches.
- **Strategy:** keep work on isolated feature branches and draft PRs; integrate in dependency order; no merge to `main`, deployment, training, or production configuration changes.
- **Next action:** reconcile the #11/#12 A2A callback branch history, then define shared A2A task/result schema fixtures and lifecycle contract before integration. Keep autonomous code execution disabled until a sandbox and independent verifier exist.


## 10. A2A contract reconciliation

### PR lineage

The repository exposes two review paths over the same A2A adapter/callback commits:

- PR #4 is the original Copilot GitHub Issue adapter branch.
- PR #12 targets the PR #4 branch and contains the callback inbox child changes.
- PR #11 targets `main` but points to the exact same head SHA as #12, so its diff is the combined adapter + callback path.
- PR #24 adds callback-sender endpoint hardening on top of the callback branch.

**Recommended review route:** #4 → #12 → #24. PR #11 is an alternative combined review path, not an additional feature to merge after the staged path. Leave the alternative open until the maintainer chooses; no PR was closed or merged during this audit.

### Two protocol envelopes currently exist

The callback channel uses a callback event envelope with:
- `protocol_version`, `message_id`, `task_id`, event `type`, `from`, `to`, and `created_at`.
- Event names `task.accepted`, `task.progress`, `task.completed`, and `task.failed`.
- Optional `result` and `evidence`.

The local queue bridge uses a task command envelope with:
- `task_id`, `message_id`, `type`, `from`, `to`, `created_at`, `task`, and `policy`.
- Command/lifecycle names including `task.create`, `task.status`, `task.result`, `task.blocked`, `task.review`, and `task.cancel`.

These are not interchangeable wire contracts. Do not merge them into a single loose schema. Define a versioned canonical task identity/lifecycle model and explicit adapters between task-command and callback-event envelopes. Specify allowed transitions, terminal states, duplicate semantics, timestamps, evidence shape, correlation IDs, and error responses.

### Contract validation gaps to close before end-to-end integration

- The callback JSON Schema permits additional properties inside `from` and `to`, while the top-level envelope forbids them.
- Callback `evidence` is only typed as an array in the schema; item structure and evidence provenance are not constrained there.
- The Copilot adapter's Python validation checks required fields and basic types, but does not enforce every schema constraint such as UUID formats and date-time formatting.
- Callback and task-queue envelopes both use protocol version `1.0`, but their event/type vocabularies and validation rules differ. A version label alone does not make them compatible.

**Required gate:** add schema-driven contract tests and round-trip fixtures that prove (1) task.create accepted into queue, (2) status/progress callback emitted, (3) terminal result callback persisted, and (4) duplicate/replay/conflict behavior remains deterministic.

## 11. Callback sender hardening evidence

- PR #24: [callback sender endpoint hardening](https://github.com/Rusa-Ai/RusaAi/pull/24), head `7589dfebe78ca5a247ef36f7ee7e944099db0427`.
- The sender now accepts only plain HTTP loopback base URLs, rejects credentials/query/fragment/path and remote/LAN hosts, and refuses redirects.
- Callback CI run [47701129800](https://github.com/Rusa-Ai/RusaAi/actions/runs/47701129800): completed successfully; callback unit tests and Python compile steps passed, including endpoint-policy and 301/302/307/308 redirect tests.
- PR #24 remains draft and unmerged.

## 12. Updated checkpoint

- **Completed:** repository/PR inventory, dependency map, source inspection, CI metadata review, redirect hardening PRs #22–#24 with passing CI, and A2A branch/contract reconciliation analysis.
- **Still blocked:** no single canonical A2A task/result/callback contract; no integrated runtime across PR #17–#20; no live model-server acceptance; no verified Copilot-to-callback end-to-end handshake.
- **Strategy:** prefer staged A2A review path #4 → #12 → #24; keep #11 as an unselected combined alternative; integrate local runtime chain in dependency order; do not merge, deploy, close PRs, or enable general autonomous execution.
- **Next action:** create a contract-only A2A interoperability specification and fixture set on an isolated branch, then add schema/adapter tests. This should precede protocol integration work.


## 13. Canonical A2A contract proposal and CI

- PR #25: [canonical A2A interoperability contract v1.1](https://github.com/Rusa-Ai/RusaAi/pull/25), draft and unmerged.
- Adds a proposed v1.1 schema, a migration/compatibility document, four positive message fixtures, eight schema tests, and a dedicated CI workflow.
- Initial CI run [47740197088](https://github.com/Rusa-Ai/RusaAi/actions/runs/47740197088) exposed a real validation gap: the selected JSON Schema format checker accepted a timezone-less timestamp.
- Corrective change added an explicit timezone-bearing timestamp pattern; rerun [47740254831](https://github.com/Rusa-Ai/RusaAi/actions/runs/47740254831) completed successfully.
- Final CI evidence: schema meta-validation passed; all four positive fixtures and four negative cases passed (8 tests total).
- This is a proposal only. No v1.0 adapter or runtime was changed, and no end-to-end task/event round trip is claimed.

## 14. Updated checkpoint

- **Completed:** P0 audit; PR lineage/contract divergence analysis; redirect hardening in PRs #22–#24 with successful CI; canonical A2A v1.1 proposal and schema/fixture CI in PR #25.
- **Remaining:** independent design review; select one A2A PR route; implement explicit v1.0 adapters; integrate #17–#20 in dependency order; test persistent replay/sequence handling; verify live local model and Copilot handshake.
- **Strategy:** keep all PRs open and isolated; no merge, close, deployment, training, secret, or permission changes.
- **Next action:** obtain maintainer review of PR #25's protocol boundary and sequence semantics, then implement the legacy v1.0 adapters and cross-protocol round-trip tests only after the contract is accepted.
