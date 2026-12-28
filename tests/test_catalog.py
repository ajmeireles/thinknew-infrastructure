import copy
import json
import shutil
import tempfile
import unittest
from pathlib import Path
from scripts.validate_catalog import ROOT, scan_public, validate

class CatalogueTests(unittest.TestCase):
    def test_baseline(self):
        self.assertEqual(validate(), [])

    def mutate(self, mutation):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            for name in ("catalog", "evidence"):
                shutil.copytree(ROOT / name, root / name)
            path = root / "catalog/components.json"
            data = json.loads(path.read_text())
            mutation(data)
            path.write_text(json.dumps(data))
            return validate(root)

    def test_reject_duplicate(self):
        def duplicate(data):
            data["components"].append(copy.deepcopy(data["components"][0]))
        self.assertTrue(any("duplicate" in e for e in self.mutate(duplicate)))

    def test_reject_pass_without_direct_evidence(self):
        def promote(data):
            data["components"][0]["capabilities"][0]["validation"] = "PASS"
        self.assertTrue(any("lacks matching evidence" in e for e in self.mutate(promote)))

    def test_reject_missing_evidence(self):
        def missing(data):
            data["components"][0]["capabilities"][0]["evidence"] = ["evidence/not-present.json"]
        self.assertTrue(any("invalid evidence reference" in e for e in self.mutate(missing)))

    def test_redact_pattern(self):
        self.assertTrue(scan_public("ghp_" + "x" * 36))
        self.assertFalse(scan_public("Use a placeholder for an API key."))
