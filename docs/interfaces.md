# Interface inventory

Consult the exact capability in [the catalogue](../catalog/components.json) before use. This page is a starting point for contract research, not a complete OpenAPI specification. Paths below are generic; account-specific hosts and IDs are intentionally excluded.

## OpenHands Cloud and Agent Server

Sources: [OpenHands product overview](https://docs.openhands.dev/overview/introduction), [Cloud getting started](https://docs.openhands.dev/openhands/usage/cloud/openhands-cloud), [upstream API skill](https://github.com/OpenHands/extensions/blob/main/skills/openhands-api/SKILL.md), [Software Agent SDK](https://github.com/OpenHands/software-agent-sdk).

Historical integration surface (2026-12-27; recheck source and schema before live use):

| Surface | Operation | Reported observation / caveat |
|---|---|---|
| Cloud application API | GET /api/v1/app-conversations | Existing conversation status read reported |
| Cloud application API | POST /api/v1/app-conversations | Creates conversation; quota and explicit approval |
| Cloud application API | GET /api/v1/app-conversations/start-tasks | Start task status lookup; contract to reverify |
| Cloud application API | GET /api/v1/conversation/{conversation_id}/events/search | Event search, limit and cursor; page continuation not live-qualified |
| Cloud application API | GET /api/v1/sandboxes/search | Sandbox inventory; authentication and scope to reverify |
| Cloud application API | POST /api/v1/sandboxes/{sandbox_id}/resume | Changes execution state; not live-qualified |
| Agent Server API | GET /health | Historical HTTP 200 on own server; not proof of auth or agent execution |
| Agent Server API | GET /api/conversations/{conversation_id} | Contract to reverify against installed SDK |
| Agent Server API | GET /api/conversations/{conversation_id}/events/search | Contract to reverify |
| Agent Server API | POST /api/conversations/{conversation_id}/events | Can submit work; do not call without approval and state/authorization checks |

Cloud and Agent Server APIs are not interchangeable. Cloud API credentials and agent-server session keys are distinct. Do not send one to the other. Exact auth header, pagination, status transitions, request/response and error schemas need version-matched documentation and explicit qualification. A conversation may have a paused sandbox even if the previous execution finished. Do not assume continuation is equivalent to starting a task; do not create another conversation as an automatic fallback. Historical user-reported quota: 20 chats/day; check current account limits privately rather than hard-coding quotas.

### Private MCP connector (historical v4)

The existing connector is separate from this public repository. Historical capabilities: connection check, task start, task status, task result, event retrieval, continuation. Reported v4 changes: extract final result from the finish event rather than arbitrary latest text; bounded event projection/cursor; reject continuation when sandbox is paused rather than silently create a new conversation. Exact MCP input/output schemas, error cases and full event pagination remain to be verified. No private implementation or deployment identifiers are included here.

## Lightning AI

Sources: [Studio CLI](https://lightning.ai/docs/platform/developers/reference/cli/studio), [CLI overview](https://lightning.ai/docs/platform/developers/cli), [SSH access](https://lightning.ai/docs/platform/build/ai-studio/ssh-access).

Historical CLI 2026.12.14: `lightning studio list` succeeded; `lightning studio run-with-exit-code <studio> <command>` returned HTTP 403 (command access refused). Legacy skill example `lightning api` was not supported by this binary. Use installed `--help` and current CLI docs; do not guess commands from old instructions. SSH to an already-running Studio from the user's Mac was reported successful. Direct LLM access, autonomous remote execution, persistence after compute restart and cost limits are not yet qualified. Never start or resize compute automatically.

## GitHub

Sources: [REST API](https://docs.github.com/en/rest), [GitHub Actions](https://docs.github.com/en/actions), [GitHub CLI](https://cli.github.com/manual/).

Use repository files, Issues, commits, PRs and workflow run results to maintain continuity. Prefer the installed connector if it provides access; inspect tool schemas, especially for create repository, write workflow, dispatch, and run logs. Do not assume identical tools across agents. A GitHub-hosted runner executes a CI workflow, not an always-running autonomous LLM.

## Other platforms

ChatGPT Sites/MCP, Cloudflare and Docker are inventory entries with separate qualification status. Their API/CLI inventory and private reuse prerequisites are pending; no deployment change authorized.

## Cloudflare

Sources: [Cloudflare API](https://developers.cloudflare.com/api/), [Workers](https://developers.cloudflare.com/workers/).

The connected MCP exposes identity, OpenAPI discovery and API execution. Discover exact contracts before execution. Authorized GET /zones (name filter) and GET /zones/{zone_id}/dns_records (pagination) succeeded on 2026-12-28; see [sanitized evidence](../evidence/cloudflare-read-2026-12-28.json). No write, deployment or cost qualification. Do not infer Workers plan from zone plan. Recover prior project evidence only as needed; retain provenance and keep private account configuration outside this public repository.

### Workers Free documented constraints (2026-12-28)

[Limits](https://developers.cloudflare.com/workers/platform/limits/): 64 MiB uncompressed bundle, 10 ms CPU/request, 128 MB memory, 100,000 requests/day. [September 2026 change](https://developers.cloudflare.com/changelog/post/2026-09-04-increased-worker-size-limit/) removed compressed size limits. [Hyperdrive pricing](https://developers.cloudflare.com/hyperdrive/platform/pricing/): 100,000 database statements/day on Free; requires an existing database. These are documented limits, not runtime qualification or account entitlement verification. No paid activation.

### Subsequent zone observation — 2026-12-28

Read-only Cloudflare MCP zone lookup now returns `active` for the previously pending project domain, on Free Website plan. This confirms zone activation, not DNS record completeness, DNSSEC, Workers entitlement or application availability. No account changes or deployment performed.


### Managed PostgreSQL candidate — Neon Free (2026-12-28)

DOCUMENTED / NOT TESTED. Official https://neon.com/docs/introduction/plans and https://neon.com/pricing describe a permanent Free plan without a credit card, 100 CU-hours, 1 GB storage and 5 GB transfer per project, scale-to-zero after five minutes, and quota enforcement without automatic paid upgrade. Cloudflare documents recommended Hyperdrive integration at https://developers.cloudflare.com/hyperdrive/examples/connect-to-postgres/postgres-database-providers/neon/ using a direct non-pooled origin connection. Hyperdrive Free allows 100,000 statements/day. Prefer an EU region, dedicated synthetic DEV database and least-privilege roles; separate migration and runtime credentials. No account, project, connection or resource created. Hosted connectivity, cold-start behavior and entitlement remain unverified. Candidate only, not production selection.

## Reusable Cloudflare application deployment

Scope: qualify a reproducible private DEV deployment using the requesting CMS as the first application, with zero additional spending and no production changes. Reuse existing GitHub CI and provider-native deployment mechanisms.

Official contracts: [Workers roles](https://developers.cloudflare.com/workers/authorization/workers/), [Workers Builds](https://developers.cloudflare.com/workers/ci-cd/builds/), [Wrangler](https://developers.cloudflare.com/workers/wrangler/).

Acceptance: least-privilege deployment identity; secure secret provisioning without disclosure; reproducible pinned build; private HTTPS deployment; application smoke tests; version update and rollback; sanitized evidence and explicit cost constraints. Each operation requires its own observed result. A simple Worker upload does not qualify application deployment.

Observed blocker: the connected execution environment rejected a combined token creation and registration request before success could be established. Token creation and registration remain unverified. Do not retry a blocked operation by circumventing safety controls. Investigate supported credential provisioning and native integration contracts. Never broaden permissions as a fallback.

Expected incremental cost: zero, subject to verified free entitlements and quotas. Hosted application deployment, secret transfer, update and rollback remain NOT TESTED.

### Native Builds readback — 2026-12-28

Direct authenticated read-only checks confirmed an existing repository-connected trigger, matching user-owned build token, and disabled automatic builds and previews. Token policy inspection via the user token details endpoint returned HTTP 403. The scope of the existing credential therefore remains unverified in this session. No build, credential or configuration mutation was attempted. Official [Builds configuration](https://developers.cloudflare.com/workers/ci-cd/builds/configuration/) documents user-owned build tokens; [granular authorization](https://developers.cloudflare.com/workers/authorization/) documents account-owned tokens for scoped Wrangler automation. Do not enable native builds or broaden credentials until the required restricted identity is established.
