"""The in-app lab checker is shelved for this release."""

import sys
import unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "htb_app_lib"))

import release_info


class LabCheckShelvedTest(unittest.TestCase):
    def test_lab_checker_is_off_by_default(self):
        self.assertFalse(release_info.lab_check_enabled())

    def test_session_header_does_not_run_or_print_a_lab_check(self):
        with mock.patch.object(release_info, "configured_machine_name", return_value="ExtBox"):
            with mock.patch.object(release_info, "check_lab", side_effect=AssertionError("lab check ran")):
                header = release_info.session_header_extra()
        self.assertIn("Helper: v", header)
        self.assertNotIn("Lab check", header)

    def test_approved_lab_list_file_is_still_present(self):
        path = Path(__file__).resolve().parents[1] / "labs" / "approved_labs.json"
        self.assertTrue(path.is_file())
        data = path.read_text(encoding="utf-8")
        self.assertIn('"labs"', data)

    def test_lookup_code_still_reads_the_shelved_list(self):
        data = release_info._load_local_labs()
        self.assertIsInstance(data, dict)
        self.assertTrue(data.get("labs"))


if __name__ == "__main__":
    unittest.main()
