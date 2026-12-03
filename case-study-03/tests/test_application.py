import hashlib
import json
import os
import shutil
import sys
import tempfile
import unittest
from unittest import mock

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from evidence_register.errors import (DuplicateError, EvidenceFileError, NotFoundError,
                                      StorageError, ValidationError)
from evidence_register.hashing import sha256_file
from evidence_register.report import build_custody_report
from evidence_register.services import Register


class RegisterTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp()
        self.data = os.path.join(self.tmp, "data")
        self.reg = Register(self.data)
        self.file = os.path.join(self.tmp, "sample.txt")
        with open(self.file, "wb") as f:
            f.write(b"evidence content")
        self.reg.register_case("CASE-001", "Cyber Cell", "Seized USB drive", "2026-11-20 10:30")
        self.reg.register_evidence("EV-001", "CASE-001", self.file)

    def tearDown(self):
        shutil.rmtree(self.tmp)

    def test_hash_matches_hashlib(self):
        self.assertEqual(sha256_file(self.file), hashlib.sha256(b"evidence content").hexdigest())
        self.assertEqual(self.reg.get_evidence("ev-001").file_size, 16)

    def test_duplicate_case_and_evidence(self):
        with self.assertRaises(DuplicateError):
            self.reg.register_case("case-001", "X", "Y")
        with self.assertRaises(DuplicateError):
            self.reg.register_evidence("EV-001", "CASE-001", self.file)

    def test_invalid_input(self):
        with self.assertRaises(ValidationError):
            self.reg.register_case("", "X", "Y")
        with self.assertRaises(ValidationError):
            self.reg.register_case("CASE-002", "X", "Y", "20-11-2026")
        with self.assertRaises(ValidationError):
            self.reg.register_case("CASE-002", "X", "Y", "2999-01-01 10:00")
        with self.assertRaises(ValidationError):
            self.reg.register_case("CASE 002!", "X", "Y")

    def test_unknown_ids(self):
        with self.assertRaises(NotFoundError):
            self.reg.register_evidence("EV-002", "CASE-999", self.file)
        with self.assertRaises(NotFoundError):
            self.reg.get_evidence("EV-404")

    def test_missing_evidence_file(self):
        with self.assertRaises(EvidenceFileError):
            self.reg.register_evidence("EV-002", "CASE-001", os.path.join(self.tmp, "nope.bin"))

    def test_permission_error_on_read(self):
        with mock.patch("builtins.open", side_effect=PermissionError):
            with self.assertRaises(EvidenceFileError):
                sha256_file(self.file)

    def test_changed_file_detected(self):
        ok, _, _ = self.reg.verify_evidence("EV-001")
        self.assertTrue(ok)
        with open(self.file, "ab") as f:
            f.write(b"!")
        ok, recorded, current = self.reg.verify_evidence("EV-001")
        self.assertFalse(ok)
        self.assertNotEqual(recorded, current)

    def test_custody_events_are_append_only(self):
        self.reg.record_transfer("EV-001", "Intake Officer", "Examiner Rao", "Analysis")
        with open(self.reg.log.path, encoding="utf-8") as f:
            first = f.read()
        self.reg.record_transfer("EV-001", "Examiner Rao", "Supervisor Iyer", "Review")
        with open(self.reg.log.path, encoding="utf-8") as f:
            after = f.read()
        self.assertTrue(after.startswith(first))
        events, problems = self.reg.events_for("EV-001")
        self.assertEqual(len(events), 2)
        self.assertEqual(problems, [])

    def test_giver_must_be_current_holder(self):
        self.reg.record_transfer("EV-001", "Intake Officer", "Examiner Rao", "Analysis")
        with self.assertRaises(ValidationError):
            self.reg.record_transfer("EV-001", "Someone Else", "Supervisor Iyer", "Review")
        with self.assertRaises(ValidationError):
            self.reg.record_transfer("EV-001", "Examiner Rao", "examiner rao", "Self")

    def test_edited_log_is_detected(self):
        self.reg.record_transfer("EV-001", "Intake Officer", "Examiner Rao", "Analysis")
        self.reg.record_transfer("EV-001", "Examiner Rao", "Supervisor Iyer", "Review")
        with open(self.reg.log.path, encoding="utf-8") as f:
            lines = f.readlines()
        lines[0] = lines[0].replace("Analysis", "Lunch")
        with open(self.reg.log.path, "w", encoding="utf-8") as f:
            f.writelines(lines)
        self.assertTrue(any("chain broken" in p for p in self.reg.check_log()))

    def test_missing_empty_and_malformed_json(self):
        fresh = Register(os.path.join(self.tmp, "fresh"))
        self.assertEqual(fresh.cases(), [])
        self.assertTrue(os.path.exists(fresh.case_store.path))
        with open(fresh.case_store.path, "w") as f:
            f.write("")
        self.assertEqual(fresh.cases(), [])
        with open(fresh.case_store.path, "w") as f:
            f.write("[{bad json")
        with self.assertRaises(StorageError):
            fresh.cases()
        with open(fresh.case_store.path, "w") as f:
            json.dump([{"case_id": "C-1"}], f)
        with self.assertRaises(StorageError):
            fresh.cases()

    def test_failed_write_keeps_old_data(self):
        with open(self.reg.case_store.path, encoding="utf-8") as f:
            before = f.read()
        with mock.patch("evidence_register.storage.os.replace", side_effect=PermissionError):
            with self.assertRaises(StorageError):
                self.reg.register_case("CASE-002", "X", "Y")
        with open(self.reg.case_store.path, encoding="utf-8") as f:
            self.assertEqual(f.read(), before)
        self.assertEqual([n for n in os.listdir(self.data) if n.endswith(".tmp")], [])

    def test_search_and_report(self):
        case, items = self.reg.evidence_for_case("CASE-001")
        self.assertEqual(case.submitted_by, "Cyber Cell")
        self.assertEqual([i.evidence_id for i in items], ["EV-001"])
        self.reg.record_transfer("EV-001", "Intake Officer", "Examiner Rao", "Analysis")
        text = build_custody_report(self.reg, "EV-001")
        self.assertIn("Hash check now: MATCH", text)
        self.assertIn("Current holder: Examiner Rao", text)
        os.remove(self.file)
        self.assertIn("NOT CHECKED", build_custody_report(self.reg, "EV-001"))


if __name__ == "__main__":
    unittest.main(verbosity=2)
