import unittest
from scripts.backup_live import access_denied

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
