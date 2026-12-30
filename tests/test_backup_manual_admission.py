import unittest
from datetime import datetime, timezone
from scripts.backup_manual_admission import admit_first_manual, admit_first_logical, APPROVED_SET, APPROVED_LOGICAL_SET


class ManualAdmissionTests(unittest.TestCase):
    def setUp(self):
        self.now = datetime(2026, 12, 29, 22, 30, tzinfo=timezone.utc)
        self.snapshot = dict(account_ref='account', billing_period='2026-12', backup_ref='bucket', coverage='estimated_with_lag',
                             source='cloudflare-r2-analytics', observed_at='2026-12-29T22:29:00Z', concurrent_usage_reviewed=True,
                             known_pending_usage=False, observed_peak_bytes=30000, observed_operations=100, backup_bucket_bytes=0)
        self.plan = dict(target_ref='bucket', environment='dev', storage_class='Standard', encrypted=True, manual=True,
                         max_added_bytes=64*1024**2, max_operations=4)

    def decision(self, set_id=APPROVED_SET):
        return admit_first_manual(self.snapshot, self.plan, now=self.now, account_ref='account', billing_period='2026-12', backup_ref='bucket', set_id=set_id)

    def test_allowed_estimate(self): self.assertEqual(self.decision(), (True, 'MANUAL_ESTIMATE_ADMITTED'))
    def test_wrong_set(self): self.assertEqual(self.decision('next-run'), (False, 'UNAPPROVED_SET'))
    def test_stale(self):
        self.snapshot['observed_at']='2026-12-29T21:59:00Z'
        self.assertEqual(self.decision(), (False, 'STALE_OBSERVATION'))
    def test_unreviewed(self):
        self.snapshot['concurrent_usage_reviewed']=False
        self.assertEqual(self.decision(), (False, 'UNREVIEWED_USAGE'))
    def test_known_usage(self):
        self.snapshot['known_pending_usage']=True
        self.assertEqual(self.decision(), (False, 'UNREVIEWED_USAGE'))
    def test_fake_complete(self):
        self.snapshot['coverage']='complete'
        self.assertEqual(self.decision(), (False, 'WRONG_OBSERVATION_TYPE'))
    def test_destination_nonempty(self):
        self.snapshot['backup_bucket_bytes']=1
        self.assertEqual(self.decision(), (False, 'DESTINATION_NOT_EMPTY'))
    def test_margin(self):
        self.snapshot['observed_operations']=99996
        self.assertEqual(self.decision(), (False, 'MANUAL_MARGIN'))
    def test_oversized(self):
        self.plan['max_added_bytes']+=1
        self.assertEqual(self.decision(), (False, 'JOB_LIMIT'))
    def test_production(self):
        self.plan['environment']='prod'
        self.assertEqual(self.decision(), (False, 'UNPROTECTED_PLAN'))
    def test_wrong_period(self):
        self.snapshot['billing_period']='2026-11'
        self.assertEqual(self.decision(), (False, 'WRONG_SCOPE'))

    def test_logical_tag_requires_exact_mode(self):
        kw = dict(now=self.now, account_ref='account', billing_period='2026-12', backup_ref='bucket', set_id=APPROVED_LOGICAL_SET)
        self.assertEqual(admit_first_logical(self.snapshot, self.plan, **kw), (False, 'WRONG_CAPTURE_MODE'))
        self.plan['capture_mode'] = 'logical_empty_media'
        self.assertEqual(admit_first_logical(self.snapshot, self.plan, **kw), (True, 'MANUAL_ESTIMATE_ADMITTED'))
        self.assertEqual(self.decision(APPROVED_LOGICAL_SET), (False, 'UNAPPROVED_SET'))
        kw['set_id'] = APPROVED_SET
        self.assertEqual(admit_first_logical(self.snapshot, self.plan, **kw), (False, 'UNAPPROVED_SET'))

    def test_logical_preserves_cost_gate(self):
        self.plan['capture_mode'] = 'logical_empty_media'
        self.snapshot['backup_bucket_bytes'] = 1
        self.assertEqual(admit_first_logical(self.snapshot, self.plan, now=self.now, account_ref='account',
            billing_period='2026-12', backup_ref='bucket', set_id=APPROVED_LOGICAL_SET), (False, 'DESTINATION_NOT_EMPTY'))
