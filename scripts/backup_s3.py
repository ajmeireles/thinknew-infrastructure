"""Bounded R2 S3 adapter; no CLI, credential provisioning, or live execution.

Private operator must establish exact per-bucket token policies and current cost
admission. SDK fixture tests cannot qualify provider permissions or real R2.
"""
import os
import re
import time
from pathlib import Path
from .backup_runner import BackupRejected, require, bounded_file
from .backup_admission import MAX_JOB_BYTES


def make_clients(*, account_id, source_key, source_secret, destination_key, destination_secret):
    """Explicit independent credentials; no ambient AWS credential chain."""
    require(isinstance(account_id, str) and re.fullmatch(r'[0-9a-f]{32}', account_id) is not None, 'INVALID_ACCOUNT')
    require(all(isinstance(x, str) and x for x in (source_key, source_secret, destination_key, destination_secret))
            and source_key != destination_key and source_secret != destination_secret, 'INDEPENDENT_KEYS_REQUIRED')
    try:
        import boto3
        from botocore.config import Config
        config = Config(region_name='auto', signature_version='s3v4', retries={'total_max_attempts': 1, 'mode': 'standard'},
                        connect_timeout=10, read_timeout=20, proxies={}, s3={'addressing_style': 'path'},
                        request_checksum_calculation='when_required', response_checksum_validation='when_required')
        def client(key, secret):
            return boto3.session.Session().client('s3', endpoint_url=f'https://{account_id}.r2.cloudflarestorage.com',
                                                  aws_access_key_id=key, aws_secret_access_key=secret,
                                                  region_name='auto', verify=True, config=config)
        return client(source_key, source_secret), client(destination_key, destination_secret)
    except Exception:
        raise BackupRejected('S3_CLIENT_FAILED') from None


class R2Storage:
    def __init__(self, *, source_client, destination_client, source_bucket, destination_bucket, limit):
        require(source_client is not destination_client, 'INDEPENDENT_CLIENTS_REQUIRED')
        require(all(isinstance(b, str) and re.fullmatch(r'[a-z0-9][a-z0-9-]{1,61}[a-z0-9]', b) is not None
                    for b in (source_bucket, destination_bucket)) and source_bucket != destination_bucket, 'WRONG_BUCKET')
        require(type(limit) is int and 0 < limit <= MAX_JOB_BYTES, 'S3_SIZE_LIMIT')
        self.source, self.destination = source_client, destination_client
        self.source_bucket, self.destination_bucket, self.limit = source_bucket, destination_bucket, limit
        self.calls = 0

    def _count(self):
        require(self.calls < 4, 'S3_OPERATION_LIMIT')
        self.calls += 1

    def empty_media(self):
        self._count()
        try:
            result = self.source.list_objects_v2(Bucket=self.source_bucket, MaxKeys=1)
            return (result.get('IsTruncated') is False and type(result.get('KeyCount')) is int and result['KeyCount'] == 0
                    and not result.get('Contents') and not result.get('NextContinuationToken'))
        except Exception:
            raise BackupRejected('SOURCE_LIST_FAILED') from None

    @staticmethod
    def _key(key):
        require(isinstance(key, str) and re.fullmatch(r'dev/[a-z0-9][a-z0-9-]{0,63}\.tar\.age', key) is not None, 'INVALID_OBJECT_KEY')

    def create_ciphertext(self, key, path):
        self._key(key)
        size = bounded_file(path, self.limit, 'S3_SIZE_LIMIT')
        with path.open('rb') as stream:
            require(stream.readline(64) == b'age-encryption.org/v1\n', 'CIPHERTEXT_FORMAT')
            stream.seek(0)
            self._count()
            try:
                result = self.destination.put_object(Bucket=self.destination_bucket, Key=key, Body=stream,
                                                     ContentLength=size, IfNoneMatch='*', StorageClass='STANDARD')
                return result.get('ResponseMetadata', {}).get('HTTPStatusCode') == 200 and bool(result.get('ETag'))
            except Exception:
                raise BackupRejected('UPLOAD_FAILED_OR_UNKNOWN') from None

    def read_ciphertext(self, key, path, limit):
        self._key(key)
        require(type(limit) is int and 0 < limit <= self.limit, 'S3_SIZE_LIMIT')
        self._count()
        body = None
        created = False
        try:
            result = self.destination.get_object(Bucket=self.destination_bucket, Key=key)
            body = result['Body']
            size = result['ContentLength']
            require(type(size) is int and 0 < size <= limit, 'READBACK_SIZE')
            deadline = time.monotonic() + 120
            fd = os.open(path, os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600)
            created = True
            with os.fdopen(fd, 'wb') as out:
                remaining = size
                while remaining:
                    require(time.monotonic() < deadline, 'READBACK_TIMEOUT')
                    block = body.read(min(65536, remaining))
                    require(isinstance(block, bytes) and 0 < len(block) <= remaining, 'READBACK_LENGTH')
                    out.write(block)
                    remaining -= len(block)
                require(body.read(1) == b'' and time.monotonic() < deadline, 'READBACK_LENGTH')
        except Exception:
            if created:
                Path(path).unlink(missing_ok=True)
            raise BackupRejected('READBACK_FAILED') from None
        finally:
            if body is not None:
                try:
                    body.close()
                except Exception:
                    pass
