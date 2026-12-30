import io
import tempfile
import unittest
from pathlib import Path
from scripts.backup_runner import BackupRejected
from scripts.backup_s3 import R2Storage, make_clients


class FakeClient:
    def __init__(self):
        self.calls = []
        self.list_result = {'IsTruncated': False, 'KeyCount': 0}
        self.put_result = {'ResponseMetadata': {'HTTPStatusCode': 200}, 'ETag': 'fixture'}
        self.data = b'age-encryption.org/v1\nfixture-not-real-ciphertext'
        self.length = len(self.data)

    def list_objects_v2(self, **kw):
        self.calls.append(('list', kw))
        return self.list_result

    def put_object(self, **kw):
        self.calls.append(('put', {**kw, 'Body': kw['Body'].read()}))
        return self.put_result

    def get_object(self, **kw):
        self.calls.append(('get', kw))
        return {'ContentLength': self.length, 'Body': io.BytesIO(self.data)}


class StorageTests(unittest.TestCase):
    def setUp(self):
        self.source, self.dest = FakeClient(), FakeClient()
        self.adapter = R2Storage(source_client=self.source, destination_client=self.dest,
                                 source_bucket='fixture-source', destination_bucket='fixture-backup', limit=4096)
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.path = Path(self.tmp.name) / 'data.age'
        self.path.write_bytes(self.dest.data)
        self.key = 'dev/fixture.tar.age'

    def test_four_calls_no_overwrite(self):
        self.assertTrue(self.adapter.empty_media())
        self.assertTrue(self.adapter.empty_media())
        self.assertTrue(self.adapter.create_ciphertext(self.key, self.path))
        read = self.path.with_name('read.age')
        self.adapter.read_ciphertext(self.key, read, 4096)
        self.assertEqual(read.read_bytes(), self.path.read_bytes())
        self.assertEqual(self.source.calls[0], ('list', {'Bucket':'fixture-source', 'MaxKeys':1}))
        self.assertEqual(self.dest.calls[0][1]['IfNoneMatch'], '*')
        self.assertEqual(self.dest.calls[0][1]['StorageClass'], 'STANDARD')
        self.assertEqual(self.adapter.calls, 4)
        with self.assertRaisesRegex(BackupRejected, 'S3_OPERATION_LIMIT'):
            self.adapter.empty_media()

    def test_incomplete_listing_rejects(self):
        self.source.list_result = {'KeyCount': 0}
        self.assertFalse(self.adapter.empty_media())

    def test_nonempty_listing_rejects(self):
        self.source.list_result = {'KeyCount': 1, 'IsTruncated': False, 'Contents': [{'Key':'fixture'}]}
        self.assertFalse(self.adapter.empty_media())

    def test_truncated_listing_rejects(self):
        self.source.list_result = {'KeyCount': 0, 'IsTruncated': True}
        self.assertFalse(self.adapter.empty_media())

    def test_no_plaintext_put(self):
        self.path.write_bytes(b'plaintext')
        with self.assertRaisesRegex(BackupRejected, 'CIPHERTEXT_FORMAT'):
            self.adapter.create_ciphertext(self.key, self.path)
        self.assertEqual(self.adapter.calls, 0)

    def test_reject_wrong_key(self):
        with self.assertRaisesRegex(BackupRejected, 'INVALID_OBJECT_KEY'):
            self.adapter.create_ciphertext('other/fixture', self.path)

    def test_oversize_response(self):
        self.dest.length = 5000
        read = self.path.with_name('read.age')
        with self.assertRaisesRegex(BackupRejected, '^READBACK_FAILED$'):
            self.adapter.read_ciphertext(self.key, read, 4096)
        self.assertFalse(read.exists())

    def test_short_response(self):
        self.dest.length += 1
        read = self.path.with_name('read.age')
        with self.assertRaisesRegex(BackupRejected, 'READBACK_FAILED'):
            self.adapter.read_ciphertext(self.key, read, 4096)
        self.assertFalse(read.exists())

    def test_shared_keys_rejected_before_sdk(self):
        with self.assertRaisesRegex(BackupRejected, 'INDEPENDENT_KEYS_REQUIRED'):
            make_clients(account_id='0'*32, source_key='fixture', source_secret='first', destination_key='fixture', destination_secret='second')

    def test_shared_bucket_rejected(self):
        with self.assertRaisesRegex(BackupRejected, 'WRONG_BUCKET'):
            R2Storage(source_client=self.source, destination_client=self.dest, source_bucket='fixture-source', destination_bucket='fixture-source', limit=4096)
