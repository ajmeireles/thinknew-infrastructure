"""Linux tool adapter for PG17 and age 1.4.0; no provider or live entrypoint.

Only trusted, independently verified executable paths may be supplied. The
private runner must still establish read-only DB identity, TLS endpoint,
capture scope, admission and S3 credentials independently.
"""
import os
import re
import subprocess
import tempfile
from pathlib import Path
from .backup_runner import BackupRejected, require
from .backup_admission import MAX_JOB_BYTES


def _environment():
    return {"PATH": os.defpath + ":/usr/local/bin", "LC_ALL": "C"}


def pg_environment(*, host, port, database, user, password):
    """Explicit libpq parameters; no connection string or inherited PG settings."""
    require(isinstance(host, str) and re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9.-]{0,252}", host) is not None
            and "-pooler" not in host.lower(), "INVALID_DIRECT_HOST")
    require(type(port) is int and 0 < port <= 65535, "INVALID_PORT")
    require(all(isinstance(x, str) and x and "\0" not in x for x in (database, user, password)), "INVALID_DB_SETTINGS")
    return dict(_environment(), PGHOST=host, PGPORT=str(port), PGDATABASE=database,
                PGUSER=user, PGPASSWORD=password, PGSSLMODE="verify-full", PGSSLROOTCERT="system",
                PGCONNECT_TIMEOUT="10", PGOPTIONS="-c default_transaction_read_only=on")


def bounded_output(argv, target, *, limit, env, timeout=120):
    """One direct subprocess attempt on Linux, output capped by RLIMIT_FSIZE.

    Never echo stderr, command arguments, provider details or credentials.
    Caller supplies a private output directory and trusted tool paths.
    """
    require(type(limit) is int and 0 < limit <= MAX_JOB_BYTES, "TOOL_LIMIT")
    target = Path(target)
    created = False
    try:
        fd = os.open(target, os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600)
        created = True
        with os.fdopen(fd, "wb") as out:
            result = subprocess.run(["/usr/bin/prlimit", f"--fsize={limit}:{limit}", "--core=0:0", "--", *argv],
                                    stdin=subprocess.DEVNULL, stdout=out, stderr=subprocess.DEVNULL,
                                    env=env, timeout=timeout, check=False)
        require(result.returncode == 0 and 0 < target.stat().st_size <= limit, "TOOL_FAILED")
    except (OSError, ValueError, subprocess.SubprocessError, BackupRejected):
        if created:
            target.unlink(missing_ok=True)
        raise BackupRejected("TOOL_FAILED") from None


def empty_media_copy(sql):
    """Recognize the exact empty public.media COPY stream from trusted PG17 tools.

    A missing or ambiguous table is not evidence of emptiness. Never execute
    extracted SQL; the input is bounded private output from pg_restore.
    """
    if not isinstance(sql, bytes):
        return False
    lines = sql.split(b"\n")
    copies = [i for i, line in enumerate(lines) if line.startswith(b"COPY ")]
    if len(copies) != 1 or any(line.startswith(b"INSERT ") for line in lines):
        return False
    i = copies[0]
    return (re.fullmatch(rb"COPY public\.media \([^\r\n]+\) FROM stdin;", lines[i]) is not None
            and lines[i + 1:i + 2] == [b"\\."])


class BackupTools:
    def __init__(self, *, pg_dump, pg_restore, age, pg_env):
        self.pg_dump, self.pg_restore, self.age = map(str, (pg_dump, pg_restore, age))
        require(all(Path(p).is_absolute() for p in (self.pg_dump, self.pg_restore, self.age)), "TOOL_PATH")
        # Enforce the caller's explicit connection parameters; do not inherit ambient credentials.
        keys = ("PGHOST", "PGPORT", "PGDATABASE", "PGUSER", "PGPASSWORD")
        require(set(keys) <= set(pg_env), "DB_SETTINGS")
        try:
            self.pg_env = pg_environment(host=pg_env["PGHOST"], port=int(pg_env["PGPORT"]),
                                         database=pg_env["PGDATABASE"], user=pg_env["PGUSER"], password=pg_env["PGPASSWORD"])
        except (TypeError, ValueError):
            raise BackupRejected("DB_SETTINGS") from None

    def _version(self, binary, pattern):
        with tempfile.TemporaryDirectory() as work:
            path = Path(work) / "version"
            bounded_output([binary, "--version"], path, limit=4096, env=_environment(), timeout=10)
            require(re.fullmatch(pattern, path.read_text(encoding="ascii").strip()) is not None, "TOOL_VERSION")

    def verify_versions(self):
        self._version(self.pg_dump, r"pg_dump \(PostgreSQL\) 17(?:\.[0-9]+)?(?: [^\r\n]+)?")
        self._version(self.pg_restore, r"pg_restore \(PostgreSQL\) 17(?:\.[0-9]+)?(?: [^\r\n]+)?")
        self._version(self.age, r"v?1\.4\.0")

    def dump(self, path, limit):
        bounded_output([self.pg_dump, "--format=custom", "--no-password", "--lock-wait-timeout=5000"],
                       path, limit=limit, env=self.pg_env)

    def validate_dump(self, path):
        with tempfile.TemporaryDirectory() as work:
            bounded_output([self.pg_restore, "--list", str(path)], Path(work) / "toc", limit=MAX_JOB_BYTES, env=_environment())
        return True

    def validate_empty_media_archive(self, path):
        """Verify media emptiness in the actual consistent dump, not a later DB query.

        Only an empty-media logical snapshot is supported; this is not proof
        of an atomic physical R2 snapshot. No live execution is authorized here.
        """
        with tempfile.TemporaryDirectory() as work:
            output = Path(work) / "media.sql"
            bounded_output([self.pg_restore, "--data-only", "--schema=public", "--table=media",
                            "--strict-names", "--file=-", str(path)], output, limit=MAX_JOB_BYTES, env=_environment())
            return empty_media_copy(output.read_bytes())

    def encrypt(self, source, target, recipient, limit):
        require(isinstance(recipient, str) and recipient.startswith("age1pq") and recipient.isascii()
                and recipient.isalnum() and len(recipient) <= 4096, "INVALID_RECIPIENT")
        bounded_output([self.age, "--encrypt", "--recipient", recipient, str(source)],
                       target, limit=limit, env=_environment())
