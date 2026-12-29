import contextlib
import json
import tarfile
import unittest
from datetime import datetime, timezone
from pathlib import Path
from scripts.backup_runner import run_backup, BackupRejected


class FakeAdapter:
    def __init__(self):
        self.calls = []
        self.empty = [True, True]
        self.valid = True
        self.bad_cipher = False
        self.corrupt_read = False
        self.fail_put = False
        self.frozen = False
        self.work = None
        self.manifest = None

    @contextlib.contextmanager
    def quiescent(self):
        self.calls.append('freeze')
        self.frozen = True
        try:
            yield
        finally:
            self.frozen = False
            self.calls.append('thaw')

    def empty_media(self):
        assert self.frozen
        self.calls.append('list')
        return self.empty.pop(0)

    def dump(self, path, limit):
        assert self.frozen
        self.calls.append('dump')
        self.work = path.parent
        path.write_bytes(b'PGDMP synthetic fixture')

    def validate_dump(self, path):
        return self.valid

    def encrypt(self, source, target, recipient, limit):
        self.calls.append('encrypt')
        with tarfile.open(source) as tar:
            assert tar.getnames() == ['db.dump', 'manifest.json']
            self.manifest = json.load(tar.extractfile('manifest.json'))
        target.write_bytes(b'not age' if self.bad_cipher else b'age-encryption.org/v1\nsynthetic NOT ENCRYPTED fixture')

    def create_ciphertext(self, key, path):
        self.calls.append('put')
        assert key == 'dev/test-set.tar.age'
        self.cipher = path.read_bytes()
        return not self.fail_put

    def read_ciphertext(self, key, path, limit):
        self.calls.append('get')
        path.write_bytes(self.cipher + (b'x' if self.corrupt_read else b''))


class RunnerTests(unittest.TestCase):
    def setUp(self):
        self.adapter = FakeAdapter()
        self.kw = dict(adapter=self.adapter, now=datetime(2026, 12, 29, 18, 30, tzinfo=timezone.utc),
                       account_ref='test-account', billing_period='test-period', backup_ref='test-backup',
                       set_id='test-set', recipient='age1pqsyntheticfixture')
        self.kw['snapshot'] = dict(account_ref='test-account', billing_period='test-period', backup_ref='test-backup',
                                   complete=True, observed_at='2026-12-29T18:29:00Z', data_through='2026-12-29T18:28:00Z',
                                   account_peak_bytes_upper_bound=1000000, account_operations_upper_bound=50, backup_bucket_bytes=0)
        self.kw['plan'] = dict(environment='dev', storage_class='Standard', target_ref='test-backup', encrypted=True,
                               manual=True, max_added_bytes=64000, max_operations=4)

    def reject(self, code, no_put=True):
        with self.assertRaisesRegex(BackupRejected, '^' + code + '$'):
            run_backup(**self.kw)
        if no_put:
            self.assertNotIn('put', self.adapter.calls)
        self.assertFalse(self.adapter.frozen)
        if self.adapter.work:
            self.assertFalse(self.adapter.work.exists())

    def test_roundtrip_mock(self):
        result = run_backup(**self.kw)
        self.assertEqual(self.adapter.calls, ['freeze','list','dump','list','thaw','encrypt','put','get'])
        self.assertEqual(result['storage_operations'], 4)
        self.assertEqual(self.adapter.manifest['media'], {'count': 0, 'objects': []})
        self.assertEqual(self.adapter.manifest['database']['major'], 17)
        self.assertFalse(self.adapter.work.exists())

    def test_incomplete_gate(self):
        self.kw['snapshot']['complete'] = False
        self.reject('INCOMPLETE_OBSERVATION')
        self.assertEqual(self.adapter.calls, [])

    def test_nonempty_source(self):
        self.adapter.empty = [False]
        self.reject('MEDIA_NOT_EMPTY_OR_INCOMPLETE')
        self.assertNotIn('dump', self.adapter.calls)

    def test_changed_source(self):
        self.adapter.empty = [True, False]
        self.reject('MEDIA_CHANGED_OR_INCOMPLETE')

    def test_invalid_dump(self):
        self.adapter.valid = False
        self.reject('DUMP_INVALID')

    def test_bad_age_header(self):
        self.adapter.bad_cipher = True
        self.reject('CIPHERTEXT_FORMAT')

    def test_package_limit(self):
        self.kw['plan']['max_added_bytes'] = 100
        self.reject('PACKAGE_SIZE')

    def test_operation_limit(self):
        self.kw['plan']['max_operations'] = 3
        self.reject('OPERATION_LIMIT')

    def test_invalid_identifier(self):
        self.kw['set_id'] = '../escape'
        self.reject('INVALID_SET_ID')

    def test_invalid_recipient(self):
        self.kw['recipient'] = 'AGE-SECRET-KEY-FAKE'
        self.reject('INVALID_RECIPIENT')

    def test_upload_uncertain_no_retry(self):
        self.adapter.fail_put = True
        self.reject('UPLOAD_FAILED_OR_UNKNOWN', no_put=False)
        self.assertEqual(self.adapter.calls.count('put'), 1)
        self.assertNotIn('get', self.adapter.calls)

    def test_readback_corruption(self):
        self.adapter.corrupt_read = True
        self.reject('READBACK_MISMATCH', no_put=False)
        self.assertEqual(self.adapter.calls.count('get'), 1)

    def test_provider_error_sanitized(self):
        def fail(*args):
            raise RuntimeError('private fixture error')
        self.adapter.dump = fail
        self.reject('DUMP_FAILED')
