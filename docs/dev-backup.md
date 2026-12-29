# DEV backup qualification contract

This is a reusable infrastructure capability, not an enabled backup service. The first consumer is the protected CMS DEV environment. Separate private R2 Standard destination; no production scope. [Evidence](../evidence/dev-backup-qualification-2026-12-29.json) and [catalogue](../catalog/components.json) describe the qualified primitives.

## Safety and cost admission

The PO requires zero additional charges. The proposed internal ceiling is 1 GiB aggregate backup storage, 64 MiB projected additional storage and 1,000 operations per manual job, and strictly below 80% of the account-wide Standard free storage and Class A allowances. All operations are conservatively counted as Class A. Use an upper bound on peak bytes across the billing period rather than claiming exact GB-month calculation. Stop on unknown, stale, incomplete or mismatched provider observations, unknown payload/operation bounds, non-Standard storage or non-DEV target. Recheck before any job; enforce per-operation counters in the future executor. No automatic retries, retention deletion, new scheduling or paid upgrade. R2 telemetry lag and concurrent account usage mean this is a safety margin, not a provider-side hard billing cap.

`scripts/backup_admission.py` is an offline pure function; the future private adapter must derive the account, billing period, destination, observed timestamps and conservative counters from trusted provider data, never caller assertions. A 15-minute freshness bound is a proposed threshold; if provider data-through/coverage cannot be established, fail closed. No forged or manually estimated counters qualify a live execution. Run `python3 -m unittest discover -s tests -p test_backup_admission.py -v`.

## Candidate backup mechanism (not implemented)

Use version-matched PostgreSQL `pg_dump` custom format with a direct TLS connection and a restricted read-only database role. A dump is a consistent database snapshot, not an atomic snapshot of R2. Before capture, establish a controlled DEV write-quiescence window or prove an equivalent coherent-set protocol. List source objects with bounded pagination; collect bytes, metadata and checksums; confirm counts and detect changes. Package an authenticated encrypted backup set, with a unique set ID, UTC time, dump format/version, manifest and checksums. Prefer a vetted recipient-key encryption tool such as age, not custom cryptography. The PO holds the recovery private key separately from the backup writer; do not expose credentials or plaintext in repository, CI logs or artifacts. Use a private ephemeral workspace; cleanup and abort on incomplete output. Verify the encrypted copy by readback and manifest/hash; restore only into isolated resources and verify consistency before any cutover.

Official sources: [PostgreSQL 17 pg_dump](https://www.postgresql.org/docs/17/app-pgdump.html), [R2 scoped S3 credentials](https://developers.cloudflare.com/r2/api/tokens/), [R2 pricing](https://developers.cloudflare.com/r2/pricing/), [R2 analytics](https://developers.cloudflare.com/r2/platform/metrics-analytics/), [age](https://github.com/FiloSottile/age). Separate source Object Read only and destination Object Read & Write scoped to individual buckets, not an account admin token. S3-compatible API only for these permissions. A separate minimal analytics-read mechanism is needed; do not grant account-wide storage write.

## Next gate

Qualify trusted metrics coverage and the private credential/key custody arrangement with the PO. No live backup runner or schedule is enabled. Record actual data recovery, not just the provider upload. Retention and deletion require separate approved policy. An external/off-account second copy remains unqualified.

### Recovery key custody checkpoint — 2026-12-29

The PO reported a successful byte-for-byte comparison of the decrypted passphrase-encrypted recovery identity with the original local identity, using age 1.4.0. See [reported evidence](../evidence/dev-backup-key-custody-2026-12-29.json). The passphrase is kept separately in a password manager; only the public recipient is supplied to the writer. Remote synchronization and independent-device recovery are not verified. The runner must support the age 1.4 post-quantum recipient format; actual backup encryption and recovery are not yet qualified. Never publish the recipient configuration, private identity, or passphrase in this repository.
