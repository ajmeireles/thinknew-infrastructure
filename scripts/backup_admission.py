"""Pure, offline admission gate for a single bounded DEV backup.
The caller must independently obtain complete, trusted account-wide observations
for the actual billing period. This module does not query providers or authorize
credentials, copy data, or claim a provider-side spending cap.
"""
from datetime import datetime, timedelta, timezone

GIB = 1024 ** 3
MAX_JOB_BYTES = 64 * 1024 ** 2
MAX_JOB_OPERATIONS = 1000
BACKUP_CEILING = GIB
ACCOUNT_STORAGE_CEILING = 8_000_000_000
# Treat every observed or planned request as Class A; conservative for Class B.
ACCOUNT_OPERATIONS_CEILING = 800_000
MAX_OBSERVATION_AGE = timedelta(minutes=15)

def _integer(value):
    return type(value) is int and value >= 0

def _utc(value):
    if not isinstance(value, str):
        raise ValueError("invalid timestamp")
    parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
    if parsed.utcoffset() != timedelta(0):
        raise ValueError("timestamp must be UTC")
    return parsed

def admit(snapshot, plan, *, now, account_ref, billing_period, backup_ref):
    """Return a stable decision without echoing inputs or secrets."""
    try:
        if now.tzinfo is None or now.utcoffset() != timedelta(0):
            return False, "INVALID_CLOCK"
        if not account_ref or not billing_period or not backup_ref or (
            snapshot["account_ref"] != account_ref
            or snapshot["billing_period"] != billing_period
            or snapshot["backup_ref"] != backup_ref or plan["target_ref"] != backup_ref
        ):
            return False, "WRONG_SCOPE"
        if snapshot["complete"] is not True:
            return False, "INCOMPLETE_OBSERVATION"
        observed = _utc(snapshot["observed_at"])
        through = _utc(snapshot["data_through"])
        if not (through <= observed <= now and now - through <= MAX_OBSERVATION_AGE):
            return False, "STALE_OBSERVATION"
        if plan["environment"] != "dev" or plan["storage_class"] != "Standard":
            return False, "WRONG_TARGET"
        if plan["encrypted"] is not True or plan["manual"] is not True:
            return False, "UNPROTECTED_PLAN"
        fields = (
            snapshot["account_peak_bytes_upper_bound"],
            snapshot["account_operations_upper_bound"],
            snapshot["backup_bucket_bytes"],
            plan["max_added_bytes"],
            plan["max_operations"],
        )
        if not all(_integer(v) for v in fields):
            return False, "INVALID_COUNTER"
        peak, operations, existing, added, requests = fields
        if added == 0 or requests == 0 or added > MAX_JOB_BYTES or requests > MAX_JOB_OPERATIONS:
            return False, "JOB_LIMIT"
        if existing > peak:
            return False, "INCONSISTENT_STORAGE"
        if existing + added > BACKUP_CEILING:
            return False, "BACKUP_LIMIT"
        if peak + added >= ACCOUNT_STORAGE_CEILING or operations + requests >= ACCOUNT_OPERATIONS_CEILING:
            return False, "ACCOUNT_LIMIT"
        return True, "ADMITTED"
    except (KeyError, TypeError, ValueError, AttributeError, OverflowError):
        return False, "INVALID_INPUT"
