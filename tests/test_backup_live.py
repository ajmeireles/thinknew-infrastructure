import unittest
from datetime import datetime, timezone
from scripts.backup_live import access_denied, access_scope, logical_scope_reviewed

class FreezeTests(unittest.TestCase):
    def setUp(self):
        self.app = dict(id='app', domain='dev.example', type='self_hosted', self_hosted_domains=['dev.example'], options_preflight_bypass=False, destinations=[{'type':'public','uri':'dev.example'}], policies=[
            dict(id='policy', decision='deny', precedence=1, include=[{'email':{'email':'fixture@example.invalid'}}], require=[], exclude=[])])
    def check(self):
        return access_denied(self.app, app_id='app', policy_id='policy', host='dev.example')
    def test_exact_frozen(self): self.assertTrue(self.check())
    def test_allow(self):
        self.app['policies'][0]['decision']='allow'; self.assertFalse(self.check())
    def test_bypass(self):
        self.app['policies'].append({'decision':'bypass'}); self.assertFalse(self.check())
    def test_other_host(self):
        self.app['domain']='prod.example'; self.assertFalse(self.check())
    def test_other_policy(self):
        self.app['policies'][0]['id']='other'; self.assertFalse(self.check())
    def test_extra_destination(self):
        self.app['destinations'].append({}); self.assertFalse(self.check())
    def test_logical_allow_exact_scope(self):
        self.assertFalse(access_scope(self.app, app_id='app', policy_id='policy', host='dev.example', decision='allow'))
        self.app['policies'][0]['decision']='allow'
        self.assertTrue(access_scope(self.app, app_id='app', policy_id='policy', host='dev.example', decision='allow'))
        self.assertTrue(access_scope(self.app, app_id='app', policy_id='policy', host='dev.example', decision='allow', expected_email='fixture@example.invalid'))
        self.assertFalse(access_scope(self.app, app_id='app', policy_id='policy', host='dev.example', decision='allow', expected_email='other@example.invalid'))
        self.app['policies'].append({'decision':'bypass'})
        self.assertFalse(access_scope(self.app, app_id='app', policy_id='policy', host='dev.example', decision='allow'))


class LogicalScopeTests(unittest.TestCase):
    def setUp(self):
        self.now = datetime(2026, 12, 30, 10, 0, tzinfo=timezone.utc)
        self.config = dict(capture_mode='logical_empty_media', logical_empty_media_approved=True,
                           media_binding_reviewed=True, no_concurrent_deployments=True,
                           expected_access_email='fixture@example.invalid',
                           sessions_revoked=False, freeze_verified_at=None, scope_reviewed_at='2026-12-30T09:59:00Z')

    def test_fresh_scope(self):
        self.assertTrue(logical_scope_reviewed(self.config, self.now))

    def test_missing_or_false_attestation(self):
        for key in ('logical_empty_media_approved', 'media_binding_reviewed', 'no_concurrent_deployments'):
            self.assertFalse(logical_scope_reviewed(dict(self.config, **{key: False}), self.now))
            missing = self.config.copy(); del missing[key]
            self.assertFalse(logical_scope_reviewed(missing, self.now))

    def test_stale_future_or_maintenance(self):
        for time in ('2026-12-30T09:44:00Z', '2026-12-30T10:01:00Z', 'invalid'):
            self.assertFalse(logical_scope_reviewed(dict(self.config, scope_reviewed_at=time), self.now))
        self.assertFalse(logical_scope_reviewed(dict(self.config, sessions_revoked=True), self.now))
