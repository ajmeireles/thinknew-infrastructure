# Cross-Project Knowledge Governance

This repository is the shared source for reusable infrastructure knowledge across ThinkNew projects.

## Routing rule

- General provider, platform, deployment, security, cost and operational knowledge belongs here.
- General connector contracts, authentication patterns and integration behavior belong in [thinknew-connectors](https://github.com/ajmeireles/thinknew-connectors).
- Product-specific decisions belong in the repository of the product that uses them.
- Chat conversations are temporary context, not the authoritative knowledge base.

## Required evidence

Every reusable finding should record:

- provider and component;
- source URL or repository evidence;
- date and relevant version;
- scope and environment;
- observed result;
- cost or quota implications;
- security and permission implications;
- limitations and next qualification step.

Use explicit states: DOCUMENTED, RESEARCHED, REPORTED, VERIFIED, PASS, FAIL, BLOCKED, and NOT_TESTED.

Do not promote a plan, historical report or vendor documentation to a verified capability without a bounded reproducible test.

## Reuse workflow

1. Search this repository and the connector repository before starting new research.
2. Reuse an existing capability when its evidence covers the use case.
3. Investigate official sources for gaps.
4. Run the smallest safe qualification test.
5. Record the result in the responsible shared repository.
6. Link product repositories to the shared record instead of copying the whole knowledge base.
7. Keep secrets, private endpoints, customer data and unreviewed logs out of public repositories.
