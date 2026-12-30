"""Bounded manual DEV backup orchestration.

Both paths support empty media only. The original path requires write
quiescence; the logical path checks its narrower capture scope and the actual
archive. A trusted adapter enforces per-call limits and single attempts and
supplies authentic observations. Offline fixtures do not authorize live use.
"""
import hashlib
import json
import os
import re
import tarfile
import tempfile
from pathlib import Path
from datetime import timezone
from .backup_admission import admit
from .backup_manual_admission import admit_first_manual, admit_first_logical


class BackupRejected(Exception):
    """Stable sanitized failure code; do not expose provider error strings."""


def require(condition, reason):
    if condition is not True:
        raise BackupRejected(reason)


def digest(path):
    with path.open('rb') as stream:
        return hashlib.file_digest(stream, 'sha256').hexdigest()


def bounded_file(path, limit, reason):
    require(path.is_file() and not path.is_symlink() and 0 < path.stat().st_size <= limit, reason)
    return path.stat().st_size


def run_backup(*, adapter, snapshot, plan, now, account_ref, billing_period,
               backup_ref, set_id, recipient):
    """Orchestrate one admitted set. Adapter methods are deliberately unbound.

    Required adapter contract: quiescent context manager holding an independently
    enforced write freeze; empty_media() performs one bounded listing and returns
    True only for a complete empty result; dump(path, limit) and validate_dump(path)
    run PG17 custom dump and inspection; encrypt(input, output, recipient, limit)
    uses a verified age 1.4-compatible binary; create_ciphertext(key,path) is a
    conditional no-overwrite single PUT; read_ciphertext(key,path,limit) is one
    bounded GET. No implicit retries, extra requests, or delete. Each potentially
    sensitive failure is reported only by a stable code. No live adapter exists.
    """
    allowed, reason = admit(snapshot, plan, now=now, account_ref=account_ref,
                            billing_period=billing_period, backup_ref=backup_ref)
    require(allowed, reason)
    return _run_admitted(adapter=adapter, plan=plan, now=now, set_id=set_id, recipient=recipient)


def run_first_manual_backup(*, adapter, snapshot, plan, now, account_ref, billing_period, backup_ref, set_id, recipient):
    """Separate one-off assessed path; does not assert telemetry completeness."""
    allowed, reason = admit_first_manual(snapshot, plan, now=now, account_ref=account_ref,
                                         billing_period=billing_period, backup_ref=backup_ref, set_id=set_id)
    require(allowed, reason)
    return _run_admitted(adapter=adapter, plan=plan, now=now, set_id=set_id, recipient=recipient)


def run_first_logical_backup(*, adapter, snapshot, plan, now, account_ref, billing_period, backup_ref, set_id, recipient):
    """One-off logical empty-media capture; explicitly not a physical bucket snapshot."""
    allowed, reason = admit_first_logical(snapshot, plan, now=now, account_ref=account_ref,
                                          billing_period=billing_period, backup_ref=backup_ref, set_id=set_id)
    require(allowed, reason)
    return _run_admitted(adapter=adapter, plan=plan, now=now, set_id=set_id, recipient=recipient, logical=True)


def _run_admitted(*, adapter, plan, now, set_id, recipient, logical=False):
    require(isinstance(set_id, str) and re.fullmatch(r'[a-z0-9][a-z0-9-]{0,63}', set_id) is not None, 'INVALID_SET_ID')
    require(isinstance(recipient, str) and recipient.startswith('age1pq') and recipient.isascii()
            and recipient.isalnum() and len(recipient) <= 4096, 'INVALID_RECIPIENT')
    require(plan['max_operations'] >= 4, 'OPERATION_LIMIT')
    limit = plan['max_added_bytes']
    phase = 'LOGICAL_SCOPE_FAILED' if logical else 'QUIESCENCE_FAILED'
    try:
        with tempfile.TemporaryDirectory(prefix='dev-backup-') as name:
            work = Path(name)
            os.chmod(work, 0o700)
            dump, bundle, encrypted, readback = [work / p for p in ('db.dump', 'set.tar', 'set.age', 'readback.age')]
            with (adapter.logical_scope() if logical else adapter.quiescent()):
                phase = 'MEDIA_NOT_EMPTY_OR_INCOMPLETE'
                require(adapter.empty_media() is True, phase)
                phase = 'DUMP_FAILED'
                adapter.dump(dump, limit)
                size = bounded_file(dump, limit, 'DUMP_SIZE')
                require(adapter.validate_dump(dump) is True, 'DUMP_INVALID')
                if logical:
                    phase = 'ARCHIVE_MEDIA_NOT_EMPTY_OR_UNPROVEN'
                    require(adapter.validate_empty_media_archive(dump) is True, phase)
                phase = 'MEDIA_CHANGED_OR_INCOMPLETE'
                require(adapter.empty_media() is True, phase)
                manifest = {'format': 1, 'set_id': set_id, 'created_at': now.astimezone(timezone.utc).isoformat(),
                            'database': {'format': 'pg_dump-custom', 'major': 17, 'bytes': size, 'sha256': digest(dump)},
                            'media': {'count': 0, 'objects': []}}
                if logical:
                    manifest['capture_scope'] = 'logical_empty_media_not_atomic_r2'
            phase = 'PACKAGE_FAILED'
            manifest_file = work / 'manifest.json'
            manifest_file.write_text(json.dumps(manifest, sort_keys=True), encoding='utf-8')
            with tarfile.open(bundle, 'w', format=tarfile.USTAR_FORMAT) as tar:
                tar.add(dump, arcname='db.dump', recursive=False)
                tar.add(manifest_file, arcname='manifest.json', recursive=False)
            bounded_file(bundle, limit, 'PACKAGE_SIZE')
            phase = 'ENCRYPTION_FAILED'
            adapter.encrypt(bundle, encrypted, recipient, limit)
            cipher_size = bounded_file(encrypted, limit, 'CIPHERTEXT_SIZE')
            with encrypted.open('rb') as stream:
                require(stream.readline(64) == b'age-encryption.org/v1\n', 'CIPHERTEXT_FORMAT')
            # Never upload the dump or archive. Header validation is only a format
            # check, not proof of encryption; qualification must use real age.
            checksum = digest(encrypted)
            key = f'dev/{set_id}.tar.age'
            phase = 'UPLOAD_FAILED_OR_UNKNOWN'
            require(adapter.create_ciphertext(key, encrypted) is True, phase)
            phase = 'READBACK_FAILED'
            adapter.read_ciphertext(key, readback, limit)
            require(bounded_file(readback, limit, 'READBACK_SIZE') == cipher_size and digest(readback) == checksum,
                    'READBACK_MISMATCH')
            return {'set_id': set_id, 'ciphertext_bytes': cipher_size,
                    'ciphertext_sha256': checksum, 'media_count': 0, 'storage_operations': 4}
    except BackupRejected:
        raise
    except Exception:
        raise BackupRejected(phase) from None
