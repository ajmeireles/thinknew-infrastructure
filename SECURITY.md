# Public repository safety

Allowed: public vendor documentation, synthetic test fixtures, generic interface contracts, bounded sanitized observations, and original infrastructure test code.

Forbidden: secrets or tokens (including encrypted values), private URLs and resource identifiers, account configuration, private repositories or code, personal data, raw logs, screenshots and provider response bodies. Use placeholders and recheck all diffs, issues, PRs and workflow output before publication. The validator is a structural and limited pattern check; it is not a complete secret scanner.

Never put credentials in commands, workflow YAML, fixtures or logs. For any future authenticated live test, use an explicitly approved private environment, minimal permissions, a documented target, bounded time and budget, and sanitized results. Untrusted pull requests run offline fixtures only; workflows must not expose secrets or use pull_request_target to execute contributor code.

If accidental disclosure is suspected, stop publication and report privately to the maintainer. Do not repeat sensitive values in a public Issue. Credential rotation and history remediation require explicit approval.
