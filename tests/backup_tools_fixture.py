"""Explicit hosted-runner integration test: disposable PG17, real age, fake S3.
Not discovered by the default offline suite; no live endpoints or credentials.
"""
import contextlib
import hashlib
import json
import shutil
import subprocess
import tarfile
import tempfile
from datetime import datetime, timezone
from pathlib import Path
from scripts.backup_runner import run_first_logical_backup
from scripts.backup_manual_admission import APPROVED_LOGICAL_SET
from scripts.backup_live import DB_CHECK
from scripts.backup_tools import BackupTools, bounded_output, pg_environment

LIMIT = 64 * 1024 * 1024
DOCKER = '/usr/bin/docker'
CONTAINER = 'thinknew-backup-pg-fixture'


def pg(*args, stdin=None, stdout=subprocess.DEVNULL):
    return subprocess.run([DOCKER, 'exec', '-i', '-u', 'postgres', CONTAINER, *args],
                          stdin=stdin, stdout=stdout, stderr=subprocess.DEVNULL, check=True, timeout=60)


class FixtureAdapter:
    def __init__(self, tools, root):
        self.tools = tools
        self.cipher = root / 'stored.age'

    @contextlib.contextmanager
    def logical_scope(self):
        # Isolated fixture: no live provider or connected network exists.
        yield

    def empty_media(self):
        return True  # S3 intentionally simulated; no provider qualification.

    def dump(self, path, limit):
        self.tools.dump(path, limit)

    def validate_dump(self, path):
        return self.tools.validate_dump(path)

    def validate_empty_media_archive(self, path):
        return self.tools.validate_empty_media_archive(path)

    def encrypt(self, source, target, recipient, limit):
        self.tools.encrypt(source, target, recipient, limit)

    def create_ciphertext(self, key, path):
        with self.cipher.open('xb') as out, path.open('rb') as src:
            shutil.copyfileobj(src, out)
        return True

    def read_ciphertext(self, key, path, limit):
        assert self.cipher.stat().st_size <= limit
        shutil.copyfile(self.cipher, path)


def main():
    age = shutil.which('age')
    age_keygen = shutil.which('age-keygen')
    assert age and age_keygen
    pg('psql', '-X', '-v', 'ON_ERROR_STOP=1', '-d', 'postgres', '-c', 'CREATE DATABASE fixture')
    pg('psql', '-X', '-v', 'ON_ERROR_STOP=1', '-d', 'fixture', '-c',
       "CREATE ROLE fixture_reader LOGIN; CREATE TABLE sample (id int PRIMARY KEY, message text NOT NULL); INSERT INTO sample VALUES (1, 'fixture-only'); GRANT USAGE ON SCHEMA public TO fixture_reader; CREATE TABLE media (id int PRIMARY KEY); GRANT SELECT ON sample, media TO fixture_reader;")
    guard = pg('psql', '-XAt', '-U', 'fixture_reader', '-d', 'fixture', '-c', DB_CHECK, stdout=subprocess.PIPE)
    assert guard.stdout.strip() == b't'
    pg('psql', '-X', '-v', 'ON_ERROR_STOP=1', '-d', 'fixture', '-c', 'INSERT INTO media VALUES (1)')
    guard = pg('psql', '-XAt', '-U', 'fixture_reader', '-d', 'fixture', '-c', DB_CHECK, stdout=subprocess.PIPE)
    assert guard.stdout.strip() == b'f'
    pg('psql', '-X', '-v', 'ON_ERROR_STOP=1', '-d', 'fixture', '-c', 'DELETE FROM media')
    pg('createdb', 'restored')
    with tempfile.TemporaryDirectory() as work:
        root = Path(work)
        dump = root / 'pg_dump'
        restore = root / 'pg_restore'
        dump.write_text('#!/bin/sh\nif [ "$1" = --version ]; then\n  exec /usr/bin/docker exec -i -u postgres thinknew-backup-pg-fixture pg_dump --version\nfi\nexec /usr/bin/docker exec -i -u postgres thinknew-backup-pg-fixture pg_dump -U fixture_reader -d fixture "$@"\n')
        restore.write_text('#!/bin/sh\nif [ "$1" = --list ]; then\n  exec /usr/bin/docker exec -i -u postgres thinknew-backup-pg-fixture pg_restore --list < "$2"\nfi\nif [ "$1" = --data-only ]; then\n  exec /usr/bin/docker exec -i -u postgres thinknew-backup-pg-fixture pg_restore "$1" "$2" "$3" "$4" "$5" < "$6"\nfi\nexec /usr/bin/docker exec -i -u postgres thinknew-backup-pg-fixture pg_restore "$@"\n')
        dump.chmod(0o700)
        restore.chmod(0o700)
        # The fixture wrappers use isolated Unix sockets, not the live TLS path.
        tools = BackupTools(pg_dump=dump, pg_restore=restore, age=age,
                            pg_env=pg_environment(host='fixture.invalid', port=5432, database='fixture', user='fixture_reader', password='synthetic'))
        tools.verify_versions()
        # A later live zero-count is insufficient: this archive contained media.
        pg('psql', '-X', '-v', 'ON_ERROR_STOP=1', '-d', 'fixture', '-c', 'INSERT INTO media VALUES (2)')
        nonempty = root / 'nonempty.dump'
        tools.dump(nonempty, LIMIT)
        pg('psql', '-X', '-v', 'ON_ERROR_STOP=1', '-d', 'fixture', '-c', 'DELETE FROM media')
        assert not tools.validate_empty_media_archive(nonempty)
        nonempty.unlink()
        identity = root / 'identity'
        subprocess.run([age_keygen, '-o', str(identity)], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, check=True, timeout=30)
        recipient = subprocess.run([age_keygen, '-y', str(identity)], stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, check=True, timeout=30).stdout.decode('ascii').strip()
        assert recipient.startswith('age1pq')
        now = datetime.now(timezone.utc)
        snapshot = dict(account_ref='fixture', billing_period='fixture-period', backup_ref='fixture-backup',
                        coverage='estimated_with_lag', source='cloudflare-r2-analytics', observed_at=now.isoformat(),
                        concurrent_usage_reviewed=True, known_pending_usage=False, observed_peak_bytes=0,
                        observed_operations=0, backup_bucket_bytes=0)
        plan = dict(environment='dev', storage_class='Standard', target_ref='fixture-backup', encrypted=True,
                    manual=True, max_added_bytes=LIMIT, max_operations=4, capture_mode='logical_empty_media')
        adapter = FixtureAdapter(tools, root)
        result = run_first_logical_backup(adapter=adapter, snapshot=snapshot, plan=plan, now=now, account_ref='fixture',
                            billing_period='fixture-period', backup_ref='fixture-backup', set_id=APPROVED_LOGICAL_SET, recipient=recipient)
        assert result['storage_operations'] == 4
        archive = root / 'recovered.tar'
        bounded_output([age, '--decrypt', '--identity', str(identity), str(adapter.cipher)], archive, limit=LIMIT, env={'PATH': '/usr/bin:/bin', 'LC_ALL': 'C'})
        with tarfile.open(archive, 'r:') as tar:
            assert tar.getnames() == ['db.dump', 'manifest.json']
            manifest = json.load(tar.extractfile('manifest.json'))
            db = tar.extractfile('db.dump').read(LIMIT + 1)
            assert len(db) == manifest['database']['bytes'] <= LIMIT
            assert hashlib.sha256(db).hexdigest() == manifest['database']['sha256']
            assert manifest['media'] == {'count': 0, 'objects': []}
            assert manifest['capture_scope'] == 'logical_empty_media_not_atomic_r2'
            data = root / 'restored.dump'
            data.write_bytes(db)
        with data.open('rb') as stream:
            pg('pg_restore', '--exit-on-error', '--no-owner', '--no-acl', '-d', 'restored', stdin=stream)
        outcome = pg('psql', '-XAt', '-v', 'ON_ERROR_STOP=1', '-d', 'restored', '-c', 'SELECT id, message FROM sample', stdout=subprocess.PIPE)
        assert outcome.stdout.strip() == b'1|fixture-only'
    print('PASS: real PG17 dump, archive media guard (empty/nonempty), age 1.4 PQ encrypt/decrypt, manifest validation and isolated PostgreSQL restore (mock storage)')


if __name__ == '__main__':
    main()
