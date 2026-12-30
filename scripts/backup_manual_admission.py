"""One-off PO-authorized assessment; never upgrade estimated usage to completeness.
Inputs are private, independently observed by an authorized operator. A protected
single-use run identity and external state review are still required.
"""
from datetime import timedelta
from .backup_admission import MAX_JOB_BYTES, MAX_JOB_OPERATIONS, _integer, _utc

APPROVED_SET = 'infra-dev-backup-20261229-01'
APPROVED_LOGICAL_SET = 'infra-dev-backup-20261230-01'
# Intentionally much lower than the strict automated thresholds. These are
# screening thresholds for observed estimates, not mathematical upper bounds.
MAX_OBSERVED_BYTES = 1_000_000_000
MAX_OBSERVED_OPERATIONS = 100_000


def admit_first_manual(snapshot, plan, *, now, account_ref, billing_period, backup_ref, set_id):
    return _admit(snapshot, plan, now=now, account_ref=account_ref, billing_period=billing_period,
                  backup_ref=backup_ref, set_id=set_id, approved_set=APPROVED_SET)


def admit_first_logical(snapshot, plan, *, now, account_ref, billing_period, backup_ref, set_id):
    if not isinstance(plan, dict) or plan.get('capture_mode') != 'logical_empty_media':
        return False, 'WRONG_CAPTURE_MODE'
    return _admit(snapshot, plan, now=now, account_ref=account_ref, billing_period=billing_period,
                  backup_ref=backup_ref, set_id=set_id, approved_set=APPROVED_LOGICAL_SET)


def _admit(snapshot, plan, *, now, account_ref, billing_period, backup_ref, set_id, approved_set):
    try:
        if set_id != approved_set:
            return False, 'UNAPPROVED_SET'
        if now.tzinfo is None or now.utcoffset() != timedelta(0):
            return False, 'INVALID_CLOCK'
        if not all(isinstance(v, str) and v for v in (account_ref, billing_period, backup_ref)) or (
            snapshot['account_ref'] != account_ref or snapshot['billing_period'] != billing_period
            or snapshot['backup_ref'] != backup_ref or plan['target_ref'] != backup_ref
        ):
            return False, 'WRONG_SCOPE'
        if snapshot['coverage'] != 'estimated_with_lag' or snapshot['source'] != 'cloudflare-r2-analytics':
            return False, 'WRONG_OBSERVATION_TYPE'
        observed = _utc(snapshot['observed_at'])
        if not timedelta(0) <= now - observed <= timedelta(minutes=15):
            return False, 'STALE_OBSERVATION'
        if snapshot['concurrent_usage_reviewed'] is not True or snapshot['known_pending_usage'] is not False:
            return False, 'UNREVIEWED_USAGE'
        if plan['environment'] != 'dev' or plan['storage_class'] != 'Standard' or plan['encrypted'] is not True or plan['manual'] is not True:
            return False, 'UNPROTECTED_PLAN'
        values = (snapshot['observed_peak_bytes'], snapshot['observed_operations'], snapshot['backup_bucket_bytes'],
                  plan['max_added_bytes'], plan['max_operations'])
        if not all(_integer(v) for v in values):
            return False, 'INVALID_COUNTER'
        peak, ops, existing, added, requests = values
        if existing != 0:
            return False, 'DESTINATION_NOT_EMPTY'
        if not 0 < added <= MAX_JOB_BYTES or not 4 <= requests <= MAX_JOB_OPERATIONS:
            return False, 'JOB_LIMIT'
        if peak + added >= MAX_OBSERVED_BYTES or ops + requests >= MAX_OBSERVED_OPERATIONS:
            return False, 'MANUAL_MARGIN'
        return True, 'MANUAL_ESTIMATE_ADMITTED'
    except (KeyError, TypeError, ValueError, AttributeError, OverflowError):
        return False, 'INVALID_INPUT'
