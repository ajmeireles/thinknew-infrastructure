import unittest
from datetime import datetime, timezone, timedelta
from scripts.backup_admission import admit, GIB, MAX_JOB_BYTES

class BackupAdmissionTests(unittest.TestCase):
    def setUp(self):
        self.now = datetime(2026, 12, 29, 18, 30, tzinfo=timezone.utc)
        self.snapshot = dict(account_ref="fixture", billing_period="period-1",
            backup_ref="fixture-backup", complete=True, observed_at="2026-12-29T18:29:00Z",
            data_through="2026-12-29T18:25:00Z",
            account_peak_bytes_upper_bound=50_000_000,
            account_operations_upper_bound=80, backup_bucket_bytes=0)
        self.plan = dict(environment="dev", storage_class="Standard", target_ref="fixture-backup",
            encrypted=True, manual=True, max_added_bytes=1_000_000,
            max_operations=100)
    def decision(self):
        return admit(self.snapshot, self.plan, now=self.now,
            account_ref="fixture", billing_period="period-1", backup_ref="fixture-backup")
    def test_allowed(self): self.assertEqual(self.decision(), (True, "ADMITTED"))
    def test_wrong_account(self):
        self.snapshot["account_ref"]="other"
        self.assertEqual(self.decision(), (False, "WRONG_SCOPE"))
    def test_wrong_period(self):
        self.snapshot["billing_period"]="old"
        self.assertEqual(self.decision(), (False, "WRONG_SCOPE"))
    def test_incomplete(self):
        self.snapshot["complete"]=False
        self.assertEqual(self.decision(), (False, "INCOMPLETE_OBSERVATION"))
    def test_stale(self):
        self.snapshot["data_through"]="2026-12-29T18:14:00Z"
        self.assertEqual(self.decision(), (False, "STALE_OBSERVATION"))
    def test_future(self):
        self.snapshot["observed_at"]="2026-12-29T18:31:00Z"
        self.assertEqual(self.decision(), (False, "STALE_OBSERVATION"))
    def test_infrequent_access(self):
        self.plan["storage_class"]="InfrequentAccess"
        self.assertEqual(self.decision(), (False, "WRONG_TARGET"))
    def test_production(self):
        self.plan["environment"]="production"
        self.assertEqual(self.decision(), (False, "WRONG_TARGET"))
    def test_no_encryption(self):
        self.plan["encrypted"]=False
        self.assertEqual(self.decision(), (False, "UNPROTECTED_PLAN"))
    def test_no_schedule(self):
        self.plan["manual"]=False
        self.assertEqual(self.decision(), (False, "UNPROTECTED_PLAN"))
    def test_invalid_counter(self):
        for bad in (-1, True, 1.5, None):
            self.snapshot["account_operations_upper_bound"]=bad
            self.assertEqual(self.decision(), (False, "INVALID_COUNTER"))
    def test_missing_field(self):
        del self.snapshot["account_peak_bytes_upper_bound"]
        self.assertEqual(self.decision(), (False, "INVALID_INPUT"))
    def test_job_bytes_limit(self):
        self.plan["max_added_bytes"]=MAX_JOB_BYTES+1
        self.assertEqual(self.decision(), (False, "JOB_LIMIT"))
    def test_job_ops_limit(self):
        self.plan["max_operations"]=1001
        self.assertEqual(self.decision(), (False, "JOB_LIMIT"))
    def test_backup_ceiling(self):
        self.snapshot["backup_bucket_bytes"]=GIB
        self.snapshot["account_peak_bytes_upper_bound"]=GIB
        self.assertEqual(self.decision(), (False, "BACKUP_LIMIT"))
    def test_storage_ceiling(self):
        self.snapshot["account_peak_bytes_upper_bound"]=8_000_000_000
        self.assertEqual(self.decision(), (False, "ACCOUNT_LIMIT"))
    def test_operations_ceiling(self):
        self.snapshot["account_operations_upper_bound"]=799_901
        self.assertEqual(self.decision(), (False, "ACCOUNT_LIMIT"))
    def test_exact_operations_ceiling(self):
        self.snapshot["account_operations_upper_bound"]=799_900
        self.assertEqual(self.decision(), (False, "ACCOUNT_LIMIT"))
    def test_wrong_bucket(self):
        self.plan["target_ref"]="other"
        self.assertEqual(self.decision(), (False, "WRONG_SCOPE"))
    def test_inconsistent_peak(self):
        self.snapshot["backup_bucket_bytes"]=51_000_000
        self.assertEqual(self.decision(), (False, "INCONSISTENT_STORAGE"))
