# Current checkpoint

Date: 2026-12-28 (Europe/Lisbon).

Scope: independent public infrastructure knowledge base. The commit containing this file is the current documentation checkpoint.

- Catalogue, evidence, interface inventory, agent instructions and offline tests established.
- Local tests: PASS (10 tests); see [bootstrap evidence](evidence/bootstrap.json).
- Standard GitHub-hosted runner: PASS on baseline commit f7794bde89d4ffb4049b452cd842101eae634232; [run 1](https://github.com/ajmeireles/thinknew-infrastructure/actions/runs/52194281824). Connected GitHub tool also retrieved job result and logs; see [evidence](evidence/github-run-1.json).
- Historical infrastructure observations preserved separately; no new live provider qualification implied.
- No production deployments, new remote tasks, credential changes or paid services approved by this baseline.
- Fresh-agent cold replay: PASS in both [delegated ChatGPT agent](evidence/cold-replay-1.json) and [external OpenHands Cloud / DeepSeek](evidence/cold-replay-openhands.json). OpenHands independently reproduced 10/10 tests and confirmed clean Git status; [CI run 3](https://github.com/ajmeireles/thinknew-infrastructure/actions/runs/52194779026) passed on the inspected revision. Autonomous between-session scheduling remains NOT TESTED.

Next action: [Issue #4 — Consolidate OpenHands interface contracts](https://github.com/ajmeireles/thinknew-infrastructure/issues/4). Then investigate Lightning access (Issue #3) when authorized; use Issue #5 (remaining interfaces) as the next unblocked fallback. The actual open Issues are the canonical work queue; inspect current CI and Issue state before proceeding.

## Increment: INF-007 / Cloudflare

Bounded MCP zone and DNS read qualified; see [evidence](evidence/cloudflare-read-2026-12-28.json). Historical split deployment remains NOT_TESTED. Next action for this increment: qualify runtime and free-plan constraints for the requesting CMS project. Other open issues remain unchanged. CI validation pending on the proposed branch; no deployment or account changes authorized.

## Reusable deployment qualification — 2026-12-28

The approved next INF-007 scope is private DEV application deployment as a reusable infrastructure capability. See [interface inventory](docs/interfaces.md#reusable-cloudflare-application-deployment). Credential provisioning is blocked in the connected execution environment; complete hosted deployment, update and rollback remain NOT TESTED. Next action: establish a supported least-privilege credential provisioning contract without bypassing safety controls. No production changes or additional spending. Catalogue and CI reconciliation pending.

## Catalogue reconciliation — 2026-12-28

The catalogue validator rejected the deployment capability because its BLOCKED state had no matching evidence. The existing reported provisioning blocker is now linked through [sanitized evidence](evidence/cloudflare-deployment-blocked-2026-12-28.json). No validator change or status promotion. Official Workers Builds configuration currently documents user-owned build tokens; granular Wrangler authorization documents account-owned tokens scoped to individual Workers. Compatibility of the native integration with the required restricted identity remains unverified. CI verified on revision `154cd4953beb77eb3fae4771d02abf0ef940d47a`: [push run 52385578218](https://github.com/ajmeireles/thinknew-infrastructure/actions/runs/52385578218) and [PR run 52385585139](https://github.com/ajmeireles/thinknew-infrastructure/actions/runs/52385585139), direct job logs inspected, catalogue PASS and 10/10 offline tests PASS in each. Hosted deployment remains BLOCKED. Next action: establish the supported least-privilege provisioning contract. No credential operations or provider changes in this increment.

## Native Builds readback

Authenticated read-only checks confirmed the existing repository trigger, matching user-owned build token and disabled automatic builds and previews. User token policy inspection returned HTTP 403. See [interface inventory](docs/interfaces.md#native-builds-readback--2026-12-28). Deployment remains BLOCKED. Next action: inspect existing token policy through the authorized dashboard without exposing credential values or modifying configuration. CI on this documentation revision pending. No provider mutations.

## Current operational checkpoint — 2026-12-29 (supersedes earlier next actions)

Reuse this checkpoint and linked evidence before repeating provider queries. Recheck only when configuration, quota period, evidence freshness or the next operation requires it.

- CMS DEV restricted Worker credential and protected GitHub environment established; [operational evidence](https://github.com/ajmeireles/thinknew-infrastructure/pull/6#issuecomment-8182949887). Actual Worker upload authorization remains NOT TESTED.
- Hosted PostgreSQL migration PASS: 66 tables, one migration in batch 1, pooled/direct client TLS verified; [CI and independent readback](https://github.com/ajmeireles/thinknew-infrastructure/pull/6#issuecomment-8183833932). Do not repeat initial migration. Recovery timestamp 2026-12-29T11:21:50.912Z; Neon history retention 21600 seconds (6 hours), branch logical limit 1 GiB, PG17. Actual recovery NOT TESTED; timestamp is time-limited, not a durable backup.
- Cloudflare rollback baseline and storage readback: [evidence](https://github.com/ajmeireles/thinknew-infrastructure/pull/6#issuecomment-8183851940). Existing Worker version 1 at 100%; R2 uploaded/published storage zero at observation, not monthly operation usage. Subscription read HTTP 403; do not repeat identical denied request without permission or interface change.
- Official [R2 pricing](https://developers.cloudflare.com/r2/pricing/): Standard free allowance 10 GB-month, 1 million Class A and 10 million Class B operations per month; excess billable. Infrequent Access excluded. Budget alerts are not hard spending caps. [Workers limits](https://developers.cloudflare.com/workers/platform/limits/): Free 100,000 requests/day and 10 ms CPU/request; actual hosted CMS runtime fit NOT TESTED.
- Next action: resolve R2 cost exposure with a demonstrably bounded DEV configuration or explicit PO decision; qualify recovery non-destructively within authorized free resources. Do not re-research established pricing or repeat migration qualification absent a relevant change. Release flag remains disabled; no upload, promotion, production change or additional costs authorized.
- Operational continuity: prefer online authorized interfaces; Mac only as fallback. GitHub connector lacks tag creation; do not bypass protected environment review. Documentation CI pending for this checkpoint.

### Established R2 baseline — PO clarification

R2 is already activated on the account. The dedicated private Standard bucket `thinknew-cms-dev` exists; the official Payload R2 integration has passed disposable-environment qualification. Hosted application R2 operations remain NOT TESTED. Retain the established architecture; do not reopen R2 adoption, provisioning or storage selection absent a concrete defect or PO direction. Distinguish existing activation from incremental billable usage exposure. Investigate only the unresolved operational cost gate, not the already established service availability. Documentation CI #35 passed on `ceeecd60b806ec821df99c0dcd519a837c80c101` (run 52510539610). CI for this clarification pending.

### Financial policy — PO clarification (2026-12-29)

Prefer available free quotas. If a necessary operation cannot fit within the free allowance, report the reason, estimated incremental cost, billing basis and alternatives objectively to the PO before incurring additional expenditure. An absolute provider-side spending cap is not a prerequisite merely because a service has usage-based overages; assess expected usage and relevant remaining quota proportionately. This clarification supersedes earlier interpretations requiring a hard cap for R2 adoption. Existing release approvals and expenditure authorization gates remain unchanged.

## Current operational checkpoint — protected DEV and backup foundation (2026-12-29)

Supersedes earlier BLOCKED/NOT TESTED deployment and recovery observations for the specifically qualified scope, without erasing history. [Sanitized evidence](evidence/dev-backup-qualification-2026-12-29.json) and [backup contract](docs/dev-backup.md).

- Protected DEV release CI #59, version activation/rollback, hosted first-user/login, media lifecycle, content publication and anonymous access denial PASS. Temporary upload credential revoked; secret deletion PO-reported. Production readiness NOT TESTED.
- Isolated historical PostgreSQL recovery and separate private Standard R2 synthetic object recovery PASS; test resources cleaned up. Full encrypted durable backup sets and coherent cross-store recovery NOT CONFIGURED.
- Offline backup-admission module: 20/20 local unit tests PASS; catalogue and CI verification pending for this revision. Proposed bounded cost thresholds documented; no provider hard cap implied. No new credential, live backup, schedule, production or paid upgrade.
- Next action: qualify trustworthy usage coverage and private least-privilege S3/database/key custody, then implement the first bounded manual backup set. Preserve the existing release gates; no CMS build required.

### Backup key custody — 2026-12-29

- PO-reported recovery identity round-trip and exact comparison: REPORTED_PASS; [sanitized evidence](evidence/dev-backup-key-custody-2026-12-29.json). Remote synchronization and recovery on another device remain unverified.
- Existing offline admission catalogue and tests passed in [push CI #40](https://github.com/ajmeireles/thinknew-infrastructure/actions/runs/52588253381) and [PR CI #41](https://github.com/ajmeireles/thinknew-infrastructure/actions/runs/52588260309) on `0fc56db56ed00da520a85e6a1ba22a87c39558f0`.
- Next action: prepare and qualify a protected manual backup runner with age 1.4-compatible encryption; keep live execution blocked until trusted usage coverage or a separately approved bounded manual admission policy is established and restricted credentials are qualified. No actual durable backup or schedule yet. No CMS build required.

### Offline backup runner candidate — 2026-12-29

- Key custody documentary CI #42 passed ([run](https://github.com/ajmeireles/thinknew-infrastructure/actions/runs/52619055146)).
- Candidate orchestration implementation: 13/13 synthetic adapter tests PASS locally (MOCK_PASS), 20/20 admission tests PASS. [Evidence](evidence/dev-backup-runner-2026-12-29.json). No live execution; only empty source media bucket supported.
- Next action: qualify real PG17/age/S3 adapters and write quiescence, establish trusted usage coverage or separately approved bounded manual admission policy, and provision restricted credentials only for the protected runner. No actual durable backup, scheduled job, CMS build or additional spending.

### Real tool boundary and fixture checkpoint — 2026-12-29

- Prior backup runner push CI #44 passed. PO approved first bounded manual backup only after qualification and quota assessment; [authorization](https://github.com/ajmeireles/thinknew-infrastructure/commit/2dd9575eb7476d72cc5d6716d98fd0f0f2b79bb6).
- Linux tool boundary tests: 7/7 PASS locally; 40/40 local tests total; [evidence](evidence/dev-backup-tool-boundaries-2026-12-29.json). Added a no-secret real PG17/age synthetic restore fixture on a standard public hosted runner, CI pending. S3 still simulated; live TLS, write quiescence, manual cost admission path and scoped credentials remain gated. No actual durable backup or schedule.

### Real tools fixture PASS; S3 adapter candidate — 2026-12-29

- Real PG17/age 1.4 PQ encryption, decryption, manifest verification and isolated synthetic database restore PASS; [fixture run](https://github.com/ajmeireles/thinknew-infrastructure/actions/runs/52623060562). Direct CI #48 logs show catalogue and 50/50 tests PASS. [Evidence](evidence/dev-backup-real-tools-fixture-2026-12-29.json). Storage simulated, hosted TLS not tested.
- S3 adapter candidate: 10/10 local synthetic client tests PASS (MOCK_PASS), [evidence](evidence/dev-backup-s3-adapter-2026-12-29.json); 50/50 tests in local subset. SDK-model fixture CI pending.
- Next: qualify manual admission and enforce coherent write-free capture, then prepare protected live environment and restricted credentials. No actual backup, production deployment, schedule or paid upgrade.

### One-off manual execution candidate — 2026-12-29

- Infrastructure CI #50 direct logs: 60/60 tests PASS and pinned SDK model fixture PASS (MOCK_PASS); [evidence](evidence/dev-backup-sdk-fixture-2026-12-29.json).
- PO approved brief DEV-only maintenance. Exact Access application and database checked read-only; one email Allow, no bypass, media count zero. No policy/session mutation.
- Added separate first-manual admission, restrictive DB and Access checks, and exact-tag protected workflow candidate. 17/17 new local decision tests PASS (67 local subset). [Evidence](evidence/dev-backup-manual-protection-2026-12-29.json). CI pending. No environment configured, tag created, credential provisioned, live backup, schedule or production change.
- Next: verify CI, configure and verify the dedicated protected environment and scoped secrets; then fresh quota assessment and bounded maintenance/rollback. No maintenance until the job and rollback are ready.

### Empty-media archive guard — 2026-12-30

- Post-maintenance email OTP delivery and authenticated access recovered without a configuration change; separate live backup remains pending. Do not start another Access maintenance window merely to retry the pipeline.
- Added a candidate archive-level guard to inspect the actual PG17 dump for an empty public.media COPY stream, with fail-closed synthetic tests. The isolated fixture now also tests a dump containing media after the live table becomes empty. Local subset: 71/71 PASS; catalogue validation PASS. Real PG17 CI pending. [Evidence](evidence/dev-backup-empty-media-archive-2026-12-30.json).
- Next action: verify real fixture CI and decide whether the narrowed logical empty-media scope is acceptable. Then integrate and separately authorize a protected capture without Access revocation; preserve the limits, original tagged run disarmed, no production or credential changes. Physical cross-store snapshots with media still require an enforced coherence protocol.

### Protected logical successor candidate — 2026-12-30

- Previous general CI #55 PASS (81 tests); real PG17 fixture #3 failed at archive inspection invocation before encryption. Upstream REL_17_STABLE requires an explicit output file when not listing the TOC; corrected to `--file=-` and tested the exact argument contract.
- PO accepted the logical empty-media-only scope. Added separate exact-tag admission and live route retaining Access Allow, fresh deployment/binding attestation, database role and media guards, archive-level proof, two complete empty R2 listings, encryption, quota admission, conditional upload and readback. Manifest states logical scope, not atomic physical R2. Current deployed version matched reviewed CMS revision and media-only R2 binding. No configuration change.
- Available local subset tests: 81/81 PASS; catalogue PASS. [Evidence](evidence/dev-backup-logical-candidate-2026-12-30.json). New real fixture and full CI pending.
- Next: verify current real PG17 fixture and general CI; cancel obsolete waiting tag (never reuse), verify successor exact tag and original required PO review/no bypass/environment disarmed, re-observe quota and scope, obtain separate approval. No live backup, restoration, maintenance, paid upgrade or production change.

## Current checkpoint — protected backup and operator recovery (2026-12-30)

Supersedes earlier pending observations within the narrow logical empty-media scope. Preserve the earlier failed attempts and evidence.

- Exact qualified candidate `099cb31cc672b1c66bdf26cb27fd4ab566afedf5`: CI #57 [91 tests PASS](https://github.com/ajmeireles/thinknew-infrastructure/actions/runs/52727662776), real PG17/age fixture [PASS](https://github.com/ajmeireles/thinknew-infrastructure/actions/runs/52727662770). Original waiting run cancelled before execution; protected successor [run #2](https://github.com/ajmeireles/thinknew-infrastructure/actions/runs/52728090939) PASS. Independent object listing and readback matched; protected arm false. [Direct evidence](evidence/dev-backup-live-2026-12-30.json).
- PO-reported actual ciphertext verification, local decryption, manifest/database integrity and isolated PG17 restore REPORTED_PASS; [operator evidence](evidence/dev-backup-operator-restore-2026-12-30.json). Local disposable container/plaintext cleanup confirmation pending. Preserve encrypted backup/key; app boot on restored database not tested.
- [Backup contract and retrospective](docs/dev-backup.md) record positive outcomes, failed maintenance/OTP and tool-contract findings, safeguards and scope limits. No repeat backup, Access change, credential rotation, deployment or CI build for this documentary checkpoint. Temporary dedicated credentials retain original expiry; no ongoing backup schedule. Before reuse refresh expiry, permissions and admission; no automatic retries.
- Resource governance: use the least sufficient computational effort, prefer the PO-selected instant model when offered and do not switch models/effort without PO action. Treat model selection as an operator control, not a guarantee of tool enforcement. Reuse verified results; repeat builds only for material code/config/contract changes or an explicit required gate. Prefer authorized standard free runners and read-only connectors; use browser or PO Mac only as necessary. Assess provider quota, telemetry lag, concurrency and anticipated incremental costs; never incur new spending without PO authorization. This complements existing financial/security policy, not a waiver of checks or approval rules.
- Next: confirm operator cleanup; CMS [Draft PR #6](https://github.com/ajmeireles/thinknew-cms/pull/6) may proceed to isolated synthetic Milestone D after PO scope decision. Infrastructure follow-up only as demanded: application-start recovery, coherent nonempty-media backup, retention/schedule, load/cost and production-strength security; no speculative infrastructure expansion. Connectors ownership gate independent.
