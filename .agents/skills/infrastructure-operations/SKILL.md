---
name: infrastructure-operations
description: Discover, qualify, reuse, and maintain infrastructure capabilities and evidence without relying on chat memory.
---

# Infrastructure operations

Read root AGENTS.md, STATUS.md, and SECURITY.md first. Use catalog/components.json to locate the capability. Follow docs/qualification.md for evidence and classification, then docs/interfaces.md for provider-specific contracts. Evidence paths are repository-relative.

For research, favor official documentation and version-matched upstream source. For each API, SDK, MCP tool and CLI command, establish identity/authentication, availability, contract, limits, side effects, error handling, version, source, and validation status; avoid undocumented guesses. For unknown contracts, open one focused Issue instead of executing a speculative operation.

Run:

```sh
python3 scripts/validate_catalog.py
python3 -m unittest discover -s tests -v
```

Use the existing test fixture patterns for new reproducible checks. A successful mock is evidence of client behavior only. Read current Issues and CI before picking work. Update records and checkpoint; do not create a second parallel knowledge base.
