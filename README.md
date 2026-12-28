# ThinkNew Infrastructure

A public, versioned inventory of infrastructure capabilities, research, APIs, operational procedures and reproducible qualification tests. It is not a product application or a deployment platform.

## Start here

- [AGENTS.md](AGENTS.md) — mandatory entry point for humans and AI agents.
- [STATUS.md](STATUS.md) — current checkpoint and next action.
- [catalog/components.json](catalog/components.json) — authoritative machine-readable capability inventory.
- [docs/qualification.md](docs/qualification.md) — evidence and status rules.
- [docs/interfaces.md](docs/interfaces.md) — API, SDK, CLI and MCP reference inventory.
- [evidence/](evidence/) — sanitized, dated evidence summaries.
- [GitHub Issues](https://github.com/ajmeireles/thinknew-infrastructure/issues) — work queue.
- [GitHub Actions](https://github.com/ajmeireles/thinknew-infrastructure/actions) — executable checks and results.

## Reproduce the baseline

Requires Python 3.11+ (standard library only). From the repository root:

```sh
python3 scripts/validate_catalog.py
python3 -m unittest discover -s tests -v
```

The same checks run in GitHub Actions on a standard hosted Linux runner. Tests include a local HTTP fixture; they do not call production services or paid APIs.

Use component records to decide what is suitable for a new project. A documented interface is not necessarily accessible, implemented, or tested. Read the capability-level evidence and limits before reuse.

Architecture inspiration: [Backstage catalog descriptors](https://backstage.io/docs/features/software-catalog/descriptor-format/) and the repository-local agent instructions and skills pattern used by [Payload CMS](https://github.com/payloadcms/payload). Neither application is required or installed.

No licence has been selected. Do not infer a licence from public visibility.
