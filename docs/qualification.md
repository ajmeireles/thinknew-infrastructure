# Qualification and evidence

The component catalogue is authoritative for structured status. Interface notes describe contracts and link to source material; evidence files describe observations. GitHub Issues track pending work. STATUS.md points to the next task rather than duplicating the full queue.

Each capability has independent fields:
- **research**: NOT_TESTED, DOCUMENTED.
- **access** and **implementation**: UNKNOWN, REPORTED, VERIFIED, BLOCKED.
- **validation**: NOT_TESTED, REPORTED_PASS, MOCK_PASS, PASS, FAIL, BLOCKED.

PASS means the precise claim was directly observed using a real implementation in the stated environment. MOCK_PASS covers a synthetic dependency; REPORTED_PASS covers user or agent-reported outcomes without independent replay. None imply production readiness. An unavailable or forbidden operation is BLOCKED, never PASS. A partially verified component needs separate capability entries.

Every observation identifies the date, specific capability, evidence kind, environment/version, outcome, and limitations. Prefer an immutable run or commit link when public and safe, with scope and reproduction commands. Keep sanitized results in Git because CI log retention is finite. Mark unverified facts explicitly. Requalify after relevant version, configuration, access, or contract changes.

## Execution

1. Select the smallest qualifying test and identify expected outcome, safety constraints, version, environment, and dependency.
2. Validate catalogue and fixtures locally or in a standard GitHub-hosted runner first.
3. For live authenticated tests, use a separately authorized private execution context; avoid side effects, new conversations and unsupported operations. Record failure/blocked results as useful evidence.
4. Inspect the result, persist sanitized evidence, update the exact capability, and link Issue/PR. Never infer live access from an offline result.

## Continuity acceptance test

Give a fresh agent only the public repository URL and task “Read the repository; report the objective, restrictions, capability status and next action; do not modify anything.” Compare against AGENTS.md, STATUS.md, current Issues and the catalogue. It must distinguish reported, mock, real and blocked claims, find evidence without chat history, and identify the correct next action. Record the observed transcript summary and revision. The first scoped fresh-agent replay is recorded in [evidence/cold-replay-1.json](../evidence/cold-replay-1.json). It used a delegated agent without parent conversation history. A second replay on OpenHands Cloud (DeepSeek V4.1 Flash, free profile) also passed the same read-only criteria and independently ran all ten tests; see [evidence/cold-replay-openhands.json](../evidence/cold-replay-openhands.json). This does not qualify autonomous scheduling or every external model.

## Official guidance

- [GitHub Actions billing and usage](https://docs.github.com/en/actions/concepts/billing-and-usage): standard hosted runners are free for public repositories; platform limits and terms still apply.
- [GitHub Actions security guidance](https://docs.github.com/en/actions/security-for-github-actions/security-guides/security-hardening-for-github-actions).
