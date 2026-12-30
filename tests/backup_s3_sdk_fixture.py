"""Actual boto3/botocore model validation with Stubber only; no network calls."""
import io
import tempfile
from pathlib import Path
from botocore.stub import Stubber, ANY
from botocore.response import StreamingBody
from scripts.backup_s3 import make_clients, R2Storage


def main():
    source, dest = make_clients(account_id='0'*32, source_key='fixture-source', source_secret='fixture-source-secret',
                                destination_key='fixture-dest', destination_secret='fixture-dest-secret')
    for client in (source, dest):
        assert client.meta.config.retries['total_max_attempts'] == 1
        assert client.meta.config.signature_version == 's3v4'
        assert client.meta.config.request_checksum_calculation == 'when_required'
    data = b'age-encryption.org/v1\nfixture-not-real-ciphertext'
    key = 'dev/sdk-fixture.tar.age'
    with Stubber(source) as source_stub, Stubber(dest) as dest_stub, tempfile.TemporaryDirectory() as work:
        for _ in range(2):
            source_stub.add_response('list_objects_v2', {'IsTruncated': False, 'KeyCount': 0}, {'Bucket':'fixture-source', 'MaxKeys':1})
        dest_stub.add_response('put_object', {'ResponseMetadata':{'HTTPStatusCode':200}, 'ETag':'"fixture"'},
                               {'Bucket':'fixture-backup', 'Key':key, 'Body':ANY, 'ContentLength':len(data), 'IfNoneMatch':'*', 'StorageClass':'STANDARD'})
        dest_stub.add_response('get_object', {'Body':StreamingBody(io.BytesIO(data), len(data)), 'ContentLength':len(data)},
                               {'Bucket':'fixture-backup', 'Key':key})
        s3 = R2Storage(source_client=source, destination_client=dest, source_bucket='fixture-source', destination_bucket='fixture-backup', limit=4096)
        path = Path(work) / 'source.age'
        path.write_bytes(data)
        read = Path(work) / 'read.age'
        assert s3.empty_media() and s3.empty_media()
        assert s3.create_ciphertext(key, path)
        s3.read_ciphertext(key, read, 4096)
        assert read.read_bytes() == data and s3.calls == 4
        source_stub.assert_no_pending_responses()
        dest_stub.assert_no_pending_responses()
    print('PASS: pinned boto3/botocore S3 model, conditional PUT, bounded GET (Stubber, no provider connection)')


if __name__ == '__main__':
    main()
