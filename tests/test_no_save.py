"""--no-save test mode works on a temporary copy and never writes into the clone."""

import json
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "htb_app_lib"))

import htb_app


class NoSaveTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        base = Path(self.tmp.name)
        self.clone_labs = base / "clone_machines"
        lab = self.clone_labs / "s1_box"
        lab.mkdir(parents=True)
        (lab / "notes.md").write_text("# box\n", encoding="utf-8")
        self.config_path = base / "config.json"
        self.config_path.write_text(json.dumps({
            "student_id": "s1", "machine_name": "Box", "target_ip": "10.10.10.10",
            "workspace_root": str(self.clone_labs),
        }), encoding="utf-8")
        self.temp_root = base / "tmp"
        self.temp_root.mkdir()

    def tearDown(self):
        htb_app.cleanup_no_save()
        self.tmp.cleanup()

    def test_uses_a_temporary_copy(self):
        before = self.config_path.read_text(encoding="utf-8")
        test_config = htb_app.setup_no_save(self.config_path, temp_root=self.temp_root)
        folder = test_config.parent
        self.assertTrue(folder.name.startswith(htb_app.NO_SAVE_PREFIX))
        self.assertEqual(folder.parent, self.temp_root)
        cfg = json.loads(test_config.read_text(encoding="utf-8"))
        self.assertEqual(Path(cfg["workspace_root"]), folder / "machines")
        # existing labs are copied, so the GUI can be tried on real data
        self.assertTrue((folder / "machines" / "s1_box" / "notes.md").is_file())
        # writing in the copy leaves the original alone
        (folder / "machines" / "s1_box" / "notes.md").write_text("changed", encoding="utf-8")
        self.assertEqual((self.clone_labs / "s1_box" / "notes.md").read_text(encoding="utf-8"), "# box\n")
        self.assertEqual(self.config_path.read_text(encoding="utf-8"), before)

    def test_cleanup_deletes_the_copy(self):
        folder = htb_app.setup_no_save(self.config_path, temp_root=self.temp_root).parent
        htb_app.cleanup_no_save()
        self.assertFalse(folder.exists())

    def test_pages_are_marked_as_test_mode(self):
        self.assertIn(b'<html lang="en">', htb_app._page("index.html"))
        self.assertNotIn(b'<html lang="en" data-nosave="1">', htb_app._page("index.html"))
        htb_app.setup_no_save(self.config_path, temp_root=self.temp_root)
        self.assertIn(b'data-nosave="1"', htb_app._page("index.html"))
        self.assertIn(b'data-nosave="1"', htb_app._page("example.html"))


if __name__ == "__main__":
    unittest.main()
