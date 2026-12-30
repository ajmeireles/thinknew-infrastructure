"""One-off protected DEV backup entrypoint. No provider configuration writes.
The successor tag admits logical empty-media capture only; Access stays enabled.
Only a separately scoped Access-read token and scoped S3/DB keys are accepted.
"""
import json
import os
import re
import sys
import tempfile
from contextlib import contextmanager
from datetime import datetime, timedelta, timezone
from pathlib import Path
from urllib.request import build_opener, ProxyHandler, HTTPRedirectHandler, Request
from .backup_admission import MAX_JOB_BYTES, _utc
from .backup_manual_admission import APPROVED_LOGICAL_SET
from .backup_runner import BackupRejected, require, run_first_logical_backup
from .backup_s3 import make_clients, R2Storage
from .backup_tools import BackupTools, bounded_output, pg_environment


class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, *args, **kwargs):
        return None


def access_scope(app, *, app_id, policy_id, host, decision, expected_email=None):
    """Strictly match the existing single app and its single expected policy."""
    try:
        policies = app['policies']
        return (decision in ('allow', 'deny') and app['id'] == app_id and app['domain'] == host and app['type'] == 'self_hosted'
                and app['self_hosted_domains'] == [host] and app['options_preflight_bypass'] is False
                and app['destinations'] == [{'type': 'public', 'uri': host}] and len(policies) == 1
                and policies[0]['id'] == policy_id and policies[0]['decision'] == decision
                and policies[0]['precedence'] == 1 and len(policies[0]['include']) == 1
                and set(policies[0]['include'][0]) == {'email'}
                and (expected_email is None or policies[0]['include'][0]['email']['email'] == expected_email)
                and not policies[0].get('require') and not policies[0].get('exclude'))
    except (KeyError, TypeError, IndexError, AttributeError):
        return False


def access_denied(app, *, app_id, policy_id, host):
    return access_scope(app, app_id=app_id, policy_id=policy_id, host=host, decision='deny')


def check_access(config, token, *, decision='deny'):
    require(re.fullmatch(r'[0-9a-f]{32}', config['account_id']) is not None, 'INVALID_ACCOUNT')
    require(re.fullmatch(r'[0-9a-f-]{36}', config['access_app_id']) is not None, 'INVALID_APP')
    reason = 'ACCESS_NOT_FROZEN' if decision == 'deny' else 'ACCESS_SCOPE_CHANGED'
    url = f"https://api.cloudflare.com/client/v4/accounts/{config['account_id']}/access/apps/{config['access_app_id']}"
    try:
        opener = build_opener(ProxyHandler({}), NoRedirect())
        req = Request(url, headers={'Authorization': 'Bearer ' + token, 'Accept': 'application/json'})
        with opener.open(req, timeout=10) as response:
            raw = response.read(131073)
        require(len(raw) <= 131072, 'ACCESS_RESPONSE_LIMIT')
        data = json.loads(raw)
        require(data.get('success') is True and access_scope(data['result'], app_id=config['access_app_id'],
                policy_id=config['access_policy_id'], host=config['dev_host'], decision=decision,
                expected_email=config['expected_access_email'] if decision == 'allow' else None), reason)
    except Exception:
        raise BackupRejected(reason) from None


def logical_scope_reviewed(config, now):
    """Fresh private operator attestation, not automatic Worker-version evidence."""
    try:
        reviewed = _utc(config['scope_reviewed_at'])
        return (config['capture_mode'] == 'logical_empty_media'
                and config['logical_empty_media_approved'] is True
                and config['media_binding_reviewed'] is True
                and config['no_concurrent_deployments'] is True
                and isinstance(config['expected_access_email'], str) and '@' in config['expected_access_email']
                and config['sessions_revoked'] is False
                and config['freeze_verified_at'] is None
                and timedelta(0) <= now - reviewed <= timedelta(minutes=15))
    except (KeyError, TypeError, ValueError, OverflowError):
        return False


DB_CHECK = """SELECT (current_setting('server_version_num')::integer / 10000 = 17)
 AND (SELECT count(*) = 0 FROM public.media)
 AND pg_database_size(current_database()) <= 67108864
 AND EXISTS (SELECT 1 FROM pg_roles WHERE rolname=current_user AND NOT rolsuper AND NOT rolcreaterole
             AND NOT rolcreatedb AND NOT rolreplication AND NOT rolbypassrls)
 AND NOT EXISTS (SELECT 1 FROM pg_auth_members WHERE member=(SELECT oid FROM pg_roles WHERE rolname=current_user))
 AND NOT has_database_privilege(current_user,current_database(),'CREATE')
 AND NOT has_schema_privilege(current_user,'public','CREATE')
 AND NOT EXISTS (SELECT 1 FROM pg_namespace WHERE nspname NOT LIKE 'pg_%' AND nspname NOT IN ('information_schema','public'))
 AND NOT EXISTS (SELECT 1 FROM pg_class c JOIN pg_namespace n ON n.oid=c.relnamespace
  WHERE n.nspname='public' AND c.relkind IN ('r','p','v','m','f') AND
  (NOT has_table_privilege(current_user,c.oid,'SELECT') OR has_table_privilege(current_user,c.oid,'INSERT,UPDATE,DELETE,TRUNCATE,REFERENCES,TRIGGER,MAINTAIN')))
 AND NOT EXISTS (SELECT 1 FROM pg_class c JOIN pg_namespace n ON n.oid=c.relnamespace
  WHERE n.nspname='public' AND c.relkind='S' AND
  (NOT has_sequence_privilege(current_user,c.oid,'SELECT') OR has_sequence_privilege(current_user,c.oid,'USAGE,UPDATE')));"""


class LiveAdapter:
    def __init__(self, *, config, token, tools, storage, psql):
        self.config, self.token, self.tools, self.storage, self.psql = config, token, tools, storage, psql

    def check_database(self):
        with tempfile.TemporaryDirectory() as work:
            output = Path(work) / 'guard'
            bounded_output([self.psql, '-XAt', '--no-password', '-v', 'ON_ERROR_STOP=1', '-c', DB_CHECK],
                           output, limit=4096, env=self.tools.pg_env, timeout=30)
            require(output.read_bytes().strip() == b't', 'DB_SCOPE_OR_MEDIA_GUARD')

    def check_freeze(self):
        now = datetime.now(timezone.utc)
        freeze_time = _utc(self.config['freeze_verified_at'])
        require(self.config['sessions_revoked'] is True and self.config['writers_drained_reviewed'] is True
                and timedelta(0) <= now - freeze_time <= timedelta(minutes=15), 'FREEZE_ATTESTATION')
        check_access(self.config, self.token)
        self.check_database()

    @contextmanager
    def quiescent(self):
        self.check_freeze()
        try:
            yield
        finally:
            self.check_freeze()

    def empty_media(self): return self.storage.empty_media()
    def dump(self, path, limit): self.tools.dump(path, limit)
    def validate_dump(self, path): return self.tools.validate_dump(path)
    def encrypt(self, source, target, recipient, limit): self.tools.encrypt(source, target, recipient, limit)
    def create_ciphertext(self, key, path): return self.storage.create_ciphertext(key, path)
    def read_ciphertext(self, key, path, limit): self.storage.read_ciphertext(key, path, limit)


class LogicalEmptyMediaAdapter(LiveAdapter):
    def check_logical_scope(self):
        require(logical_scope_reviewed(self.config, datetime.now(timezone.utc)), 'LOGICAL_SCOPE_ATTESTATION')
        check_access(self.config, self.token, decision='allow')
        self.check_database()

    @contextmanager
    def logical_scope(self):
        self.check_logical_scope()
        try:
            yield
        finally:
            self.check_logical_scope()

    def validate_empty_media_archive(self, path):
        return self.tools.validate_empty_media_archive(path)


def main():
    require(os.environ.get('GITHUB_ACTIONS') == 'true' and os.environ.get('GITHUB_RUN_ATTEMPT') == '1'
            and os.environ.get('GITHUB_REF') == 'refs/tags/' + APPROVED_LOGICAL_SET and os.environ.get('BACKUP_ARMED') == 'true', 'NOT_ARMED')
    config = json.loads(os.environ['BACKUP_CONFIG'])
    require(config['environment'] == 'dev' and config['dev_host'] == config['expected_dev_host']
            and config['db_host'] == config['expected_direct_db_host'], 'TARGET_SCOPE')
    env = pg_environment(host=config['db_host'], port=config['db_port'], database=config['db_name'],
                         user=config['db_user'], password=os.environ['BACKUP_DB_PASSWORD'])
    tools = BackupTools(pg_dump='/usr/lib/postgresql/17/bin/pg_dump', pg_restore='/usr/lib/postgresql/17/bin/pg_restore',
                        age=os.environ['BACKUP_AGE_PATH'], pg_env=env)
    tools.verify_versions()
    source, dest = make_clients(account_id=config['account_id'], source_key=os.environ['BACKUP_SOURCE_KEY'],
                                source_secret=os.environ['BACKUP_SOURCE_SECRET'], destination_key=os.environ['BACKUP_DEST_KEY'],
                                destination_secret=os.environ['BACKUP_DEST_SECRET'])
    storage = R2Storage(source_client=source, destination_client=dest, source_bucket=config['source_bucket'],
                        destination_bucket=config['backup_bucket'], limit=MAX_JOB_BYTES)
    adapter = LogicalEmptyMediaAdapter(config=config, token=os.environ['BACKUP_ACCESS_READ_TOKEN'], tools=tools, storage=storage,
                          psql='/usr/lib/postgresql/17/bin/psql')
    now = datetime.now(timezone.utc)
    plan = dict(environment='dev', storage_class='Standard', target_ref=config['backup_bucket'], encrypted=True,
                manual=True, max_added_bytes=MAX_JOB_BYTES, max_operations=10, capture_mode='logical_empty_media')
    result = run_first_logical_backup(adapter=adapter, snapshot=config['quota_assessment'], plan=plan, now=now,
                                     account_ref=config['account_id'], billing_period=now.strftime('%Y-%m'),
                                     backup_ref=config['backup_bucket'], set_id=APPROVED_LOGICAL_SET, recipient=os.environ['BACKUP_RECIPIENT'])
    require(storage.calls == 4, 'STORAGE_COUNT')
    print('PASS: encrypted logical empty-media DEV backup uploaded and readback matched; operator-key restore pending')
    print('Ciphertext bytes:', result['ciphertext_bytes'])
    print('Ciphertext SHA256:', result['ciphertext_sha256'])


if __name__ == '__main__':
    try:
        main()
    except BackupRejected as exc:
        print('BACKUP BLOCKED:', str(exc), file=sys.stderr)
        sys.exit(1)
    except Exception:
        print('BACKUP BLOCKED: PRIVATE_CONFIGURATION_OR_TOOL_FAILURE', file=sys.stderr)
        sys.exit(1)
