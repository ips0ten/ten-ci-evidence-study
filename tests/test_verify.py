"""Run the actual verifier against disposable, intentionally altered releases."""
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
SUCCESS = "PASS: 200 corrected receipts"


def rewrite_first(root, rel, edit):
    path = root / rel
    rows = path.read_text(encoding="utf-8").splitlines()
    row = json.loads(rows[0])
    edit(row)
    rows[0] = json.dumps(row)
    path.write_text("\n".join(rows) + "\n", encoding="utf-8")


def wrong_digest(root):
    rewrite_first(root, "data/pytest-original.jsonl",
                  lambda row: row["reports"]["evaluated"].update(public_sha256="0"*64))


def wrong_gate(root):
    def edit(row):
        gates = row["recorded_gates"]
        gates["exit"] = not gates["exit"]
    rewrite_first(root, "data/pytest-original.jsonl", edit)


def duplicate_record(root):
    path = root / "data/node-round1.jsonl"
    rows = path.read_text(encoding="utf-8").splitlines()
    rows[1] = rows[0]
    path.write_text("\n".join(rows) + "\n", encoding="utf-8")


def missing_record(root):
    path = root / "data/producer-corrected.jsonl"
    rows = path.read_text(encoding="utf-8").splitlines()
    path.write_text("\n".join(rows[1:]) + "\n", encoding="utf-8")


def wrong_round(root):
    path = root / "data/pytest-original.jsonl"
    rows = [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines()]
    for row in rows:
        if row["round"] == "run1":
            row["round"] = "invented_round"
    path.write_text("".join(json.dumps(row) + "\n" for row in rows), encoding="utf-8")


def wrong_filename(root):
    path = root / "data/pytest-original.jsonl"
    path.rename(path.with_name("pytest-invented.jsonl"))


def duplicate_excluded(root):
    path = root / "data/producer-excluded.jsonl"
    rows = path.read_text(encoding="utf-8").splitlines()
    rows[1] = rows[0]
    path.write_text("\n".join(rows) + "\n", encoding="utf-8")


def wrong_excluded_id(root):
    rewrite_first(root, "data/producer-excluded.jsonl",
                  lambda row: row.update(id="fabricated"))


def wrong_excluded(root):
    rewrite_first(root, "data/producer-excluded.jsonl",
                  lambda row: row.update(audit_exit=0))


CASES = {
    "valid": lambda root: None,
    "empty_data": lambda root: shutil.rmtree(root / "data"),
    "missing_file": lambda root: (root / "data/pytest-original.jsonl").unlink(),
    "missing_record": missing_record,
    "duplicate_record": duplicate_record,
    "wrong_digest": wrong_digest,
    "wrong_gate": wrong_gate,
    "wrong_excluded": wrong_excluded,
    "wrong_round": wrong_round,
    "wrong_filename": wrong_filename,
    "duplicate_excluded": duplicate_excluded,
    "wrong_excluded_id": wrong_excluded_id,
}


class VerificationTests(unittest.TestCase):
    def test_entry_point(self):
        for name, mutate in CASES.items():
            for mode in ("", "-O", "-OO"):
                with self.subTest(case=name, mode=mode or "normal"):
                    with tempfile.TemporaryDirectory() as temp:
                        root = Path(temp) / "release"
                        root.mkdir()
                        for directory in ("data", "pytest", "producer", "node"):
                            shutil.copytree(ROOT / directory, root / directory)
                        shutil.copy2(ROOT / "verify.py", root)
                        mutate(root)
                        args = [sys.executable, "-I", "-B"]
                        if mode:
                            args.append(mode)
                        result = subprocess.run(
                            [*args, str(root / "verify.py")], cwd=root,
                            capture_output=True, text=True, timeout=30,
                        )
                        if name == "valid":
                            self.assertEqual(result.returncode, 0, result.stderr)
                            self.assertIn(SUCCESS, result.stdout)
                        else:
                            self.assertNotEqual(result.returncode, 0, result.stdout)
                            self.assertNotIn(SUCCESS, result.stdout)


if __name__ == "__main__":
    unittest.main()
