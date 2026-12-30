import os
import sys
import tempfile
import unittest
from unittest.mock import patch
from pathlib import Path
from scripts.backup_runner import BackupRejected
from scripts.backup_tools import BackupTools, bounded_output, empty_media_copy, pg_environment


class ToolBoundaryTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.path = Path(self.temp.name) / 'output'

    def test_explicit_db_env(self):
        env = pg_environment(host='test.example', port=5432, database='db', user='reader', password='synthetic')
        self.assertEqual(env['PGSSLMODE'], 'verify-full')
        self.assertEqual(env['PGSSLROOTCERT'], 'system')
        self.assertIn('default_transaction_read_only=on', env['PGOPTIONS'])
        self.assertNotIn('PGSERVICE', env)

    def test_reject_pooler(self):
        with self.assertRaisesRegex(BackupRejected, 'INVALID_DIRECT_HOST'):
            pg_environment(host='host-pooler.example', port=5432, database='db', user='reader', password='synthetic')

    def test_output_private(self):
        bounded_output([sys.executable, '-c', 'print("fixture")'], self.path, limit=100, env={})
        self.assertEqual(self.path.read_bytes(), b'fixture\n')
        self.assertEqual(self.path.stat().st_mode & 0o777, 0o600)

    def test_never_overwrite(self):
        self.path.write_bytes(b'original')
        with self.assertRaisesRegex(BackupRejected, 'TOOL_FAILED'):
            bounded_output([sys.executable, '-c', 'print(1)'], self.path, limit=100, env={})
        self.assertEqual(self.path.read_bytes(), b'original')

    def test_limit_cleans_partial_output(self):
        with self.assertRaisesRegex(BackupRejected, 'TOOL_FAILED'):
            bounded_output([sys.executable, '-c', 'print("x" * 10000)'], self.path, limit=32, env={})
        self.assertFalse(self.path.exists())

    def test_tool_error_sanitized(self):
        with self.assertRaisesRegex(BackupRejected, '^TOOL_FAILED$'):
            bounded_output([sys.executable, '-c', 'import sys; sys.stderr.write("private fixture"); sys.exit(1)'], self.path, limit=100, env={})
        self.assertFalse(self.path.exists())

    def test_timeout(self):
        with self.assertRaisesRegex(BackupRejected, 'TOOL_FAILED'):
            bounded_output([sys.executable, '-c', 'import time; time.sleep(2)'], self.path, limit=100, env={}, timeout=0.1)
        self.assertFalse(self.path.exists())

    def test_empty_media_archive_copy(self):
        self.assertTrue(empty_media_copy(b'-- fixture\nCOPY public.media (id, filename) FROM stdin;\n\\.\n\n'))

    def test_media_archive_nonempty(self):
        self.assertFalse(empty_media_copy(b'COPY public.media (id) FROM stdin;\n1\n\\.\n'))

    def test_media_archive_missing_or_wrong_table(self):
        for value in (b'-- no table\n', b'COPY public.other (id) FROM stdin;\n\\.\n', b'COPY other.media (id) FROM stdin;\n\\.\n'):
            self.assertFalse(empty_media_copy(value))

    def test_media_archive_ambiguous_or_truncated(self):
        header = b'COPY public.media (id) FROM stdin;\n'
        for value in (header, header + b'\\.\n' + header + b'\\.\n',
                      header + b'\\.\nINSERT INTO public.media VALUES (1);\n', 'not bytes'):
            self.assertFalse(empty_media_copy(value))

    def test_archive_explicit_stdout_no_database_connection(self):
        tools = BackupTools(pg_dump='/fixture/pg_dump', pg_restore='/fixture/pg_restore', age='/fixture/age',
            pg_env=pg_environment(host='test.example', port=5432, database='db', user='reader', password='synthetic'))
        def output(argv, target, **kw):
            self.assertEqual(argv, ['/fixture/pg_restore', '--data-only', '--schema=public', '--table=media',
                                    '--strict-names', '--file=-', str(self.path)])
            self.assertNotIn('PGPASSWORD', kw['env'])
            target.write_bytes(b'COPY public.media (id) FROM stdin;\n\\.\n')
        with patch('scripts.backup_tools.bounded_output', side_effect=output):
            self.assertTrue(tools.validate_empty_media_archive(self.path))
