"""Validate the public catalogue and referenced evidence without network access."""
import datetime
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
ID = re.compile(r"^[a-z][a-z0-9-]*(\.[a-z][a-z0-9-]*)?$")
STATES = {
    "research": {"NOT_TESTED", "DOCUMENTED"},
    "access": {"UNKNOWN", "REPORTED", "VERIFIED", "BLOCKED"},
    "implementation": {"UNKNOWN", "REPORTED", "VERIFIED", "BLOCKED"},
    "validation": {"NOT_TESTED", "REPORTED_PASS", "MOCK_PASS", "PASS", "FAIL", "BLOCKED"},
}
KINDS = {
    "PASS": {"direct"},
    "MOCK_PASS": {"mock"},
    "REPORTED_PASS": {"reported"},
    "FAIL": {"direct", "mock", "reported"},
    "BLOCKED": {"direct", "reported"},
}
# Limited patterns, not a replacement for human privacy review or a secret scanner.
FORBIDDEN = [
    re.compile(r"-----BEGIN (?:[A-Z]+ )*PRIVATE KEY-----"),
    re.compile(r"\b(?:ghp_|github_pat_|sk-proj-|lit_sa_)[A-Za-z0-9_-]{20,}"),
    re.compile(r"\bappgprj_[0-9a-f]{24,}\b"),
    re.compile(r"https://app\.all-hands\.dev/canvas/conversations/[A-Za-z0-9-]+"),
    re.compile(r"https://[A-Za-z0-9-]+-app\.studios\.litng\.ai"),
]

def valid_date(value):
    return isinstance(value, str) and datetime.date.fromisoformat(value).isoformat() == value

def scan_public(text):
    return [f"Pattern {i + 1} matches potentially private content" for i, pattern in enumerate(FORBIDDEN) if pattern.search(text)]

def validate(root=ROOT):
    errors = []
    data = json.loads((root / "catalog/components.json").read_text())
    if data["schema_version"] != 1 or not valid_date(data["updated"]):
        errors.append("Invalid catalogue schema version or date")
    seen = set()
    for component in data["components"]:
        cid = component["id"]
        if not ID.fullmatch(cid) or "." in cid or cid in seen:
            errors.append(f"Invalid/duplicate component: {cid}")
        seen.add(cid)
        if not component["title"] or not component["sources"] or not component["capabilities"]:
            errors.append(f"{cid}: missing title, sources or capabilities")
        if any(not isinstance(s, str) or not s.startswith("https://") for s in component["sources"]):
            errors.append(f"{cid}: invalid source URL")
        for cap in component["capabilities"]:
            name = cap["id"]
            if not ID.fullmatch(name) or not name.startswith(cid + ".") or name in seen:
                errors.append(f"Invalid/duplicate capability: {name}")
            seen.add(name)
            if not cap["title"] or not cap["limitations"]:
                errors.append(f"{name}: missing title or limitations")
            for field, states in STATES.items():
                if cap[field] not in states:
                    errors.append(f"{name}: invalid {field}")
            expected = KINDS.get(cap["validation"])
            matched = False
            for ref in cap["evidence"]:
                path = (root / ref).resolve()
                if not path.is_relative_to((root / "evidence").resolve()) or not path.is_file() or path.suffix != ".json":
                    errors.append(f"{name}: invalid evidence reference")
                    continue
                ev = json.loads(path.read_text())
                if (not valid_date(ev["date"]) or not ev["id"] or not ev["environment"]
                        or not ev["version"] or not ev["limitations"]):
                    errors.append(f"{name}: incomplete evidence")
                observations = [o for o in ev["observations"] if o["capability"] == name]
                if not observations or any(not o["detail"] for o in observations):
                    errors.append(f"{name}: missing capability observation")
                if expected and ev["kind"] in expected and any(o["outcome"] == cap["validation"] for o in observations):
                    matched = True
            if expected and not matched:
                errors.append(f"{name}: {cap['validation']} lacks matching evidence")
    # Inspect repository public text, not caches or private local artifacts.
    for path in root.rglob("*"):
        rel = path.relative_to(root)
        if any(p in {".git", "__pycache__", "private", "artifacts"} for p in rel.parts):
            continue
        if not path.is_file() or path.suffix not in {".md", ".json", ".yml", ".yaml", ".py", ".txt"}:
            continue
        if path.name in {"validate_catalog.py", "test_catalog.py"}:
            continue  # pattern definitions and deliberately synthetic negative examples
        errors.extend(f"{rel}: {e}" for e in scan_public(path.read_text()))
    return errors

if __name__ == "__main__":
    try:
        problems = validate()
    except (OSError, ValueError, KeyError, TypeError) as exc:
        # Avoid echoing raw input or secrets in CI.
        print(f"FAIL: invalid catalogue or evidence ({type(exc).__name__})")
        sys.exit(1)
    for problem in problems:
        print(problem)
    print("FAIL" if problems else "PASS: catalogue and evidence references")
    sys.exit(bool(problems))
