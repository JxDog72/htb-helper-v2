"""Continue a lab from its exported ZIP/7z, and tell open terminals from closed ones."""

import json
import os
import shutil
import subprocess
import sys
import tempfile
import time
import unittest
import zipfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "htb_app_lib"))

import htb_app
import htb_helper as engine


class RestoreTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        base = Path(self.tmp.name)
        self.machines = base / "machines"
        self.machines.mkdir()
        self.saved_state = (htb_app.STATE["config"], htb_app.STATE["config_path"], htb_app.STATE["workspace"])
        htb_app.STATE["config_path"] = base / "config.json"
        htb_app.STATE["config"] = {"workspace_root": str(self.machines)}
        self.config = {
            "student_id": "S77", "machine_name": "Lame", "target_ip": "10.129.1.5",
            "target_port": 445, "workspace_root": str(self.machines),
        }
        self.lab = engine.setup_workspace(self.config)
        (self.lab / "logs" / "session.log").write_text("===== log =====\nwhoami\n", encoding="utf-8")
        (self.lab / "logs" / "terminal2_session.log").write_text("nmap -sV\n", encoding="utf-8")
        (self.lab / "screenshots" / "shot.png").write_bytes(b"\x89PNG fake")
        notes = engine.notes_file(self.lab)
        notes.write_text(notes.read_text(encoding="utf-8") + "[10:00] [RECON] started\n", encoding="utf-8")
        old = time.time() - 86400 * 3
        os.utime(self.lab / "logs" / "session.log", (old, old))
        self.notes_before = notes.read_text(encoding="utf-8")
        self.log_mtime = int((self.lab / "logs" / "session.log").stat().st_mtime)

    def tearDown(self):
        htb_app.STATE["config"], htb_app.STATE["config_path"], htb_app.STATE["workspace"] = self.saved_state
        self.tmp.cleanup()

    def _export_and_remove(self):
        archive, _, _ = engine.create_export_archive(self.lab)
        outside = Path(self.tmp.name) / Path(archive).name
        shutil.move(archive, outside)
        shutil.rmtree(self.lab)
        return outside

    def test_round_trip_keeps_files_and_times(self):
        archive = self._export_and_remove()
        result = htb_app.restore_export(archive)
        lab = self.machines / "s77_lame"
        self.assertEqual(result["slug"], "s77_lame")
        self.assertEqual(engine.notes_file(lab).read_text(encoding="utf-8"), self.notes_before)
        self.assertEqual((lab / "logs" / "session.log").read_text(encoding="utf-8"), "===== log =====\nwhoami\n")
        self.assertTrue((lab / "logs" / "terminal2_session.log").is_file())
        self.assertTrue((lab / "screenshots" / "shot.png").is_file())
        self.assertTrue(engine.report_file(lab).is_file())
        self.assertLessEqual(abs(int((lab / "logs" / "session.log").stat().st_mtime) - self.log_mtime), 2)
        meta = json.loads(engine.metadata_path(lab).read_text(encoding="utf-8"))
        self.assertEqual((meta["student_id"], meta["machine_name"], meta["target_ip"], meta["assigned_port"]),
                         ("S77", "Lame", "10.129.1.5", 445))
        self.assertEqual(htb_app.STATE["workspace"].resolve(), lab.resolve())
        self.assertTrue((engine.json_dir(lab) / "restored.json").is_file())
        # and it now shows in the lab list like any other lab
        self.assertIn("s77_lame", [entry["id"] for entry in htb_app.list_labs()])

    def test_new_target_ip_is_used(self):
        archive = self._export_and_remove()
        htb_app.restore_export(archive, target_ip="10.129.9.9")
        self.assertEqual(htb_app.STATE["config"]["target_ip"], "10.129.9.9")

    def test_never_overwrites_an_existing_lab(self):
        archive, _, _ = engine.create_export_archive(self.lab)
        with self.assertRaisesRegex(RuntimeError, "already here"):
            htb_app.restore_export(archive)
        self.assertEqual(engine.notes_file(self.lab).read_text(encoding="utf-8"), self.notes_before)

    def _zip(self, members, links=()):
        path = Path(self.tmp.name) / "crafted.zip"
        with zipfile.ZipFile(path, "w") as zf:
            for name, data in members.items():
                zf.writestr(name, data)
            for name in links:
                info = zipfile.ZipInfo(name)
                info.external_attr = (0o120777 << 16)
                zf.writestr(info, "/etc/passwd")
        return path

    def test_refuses_path_traversal(self):
        bad = self._zip({"x_box/x_box_notes/notes.md": "# x", "../escape.txt": "no", "x_box_report/report.md": "r"})
        with self.assertRaisesRegex(RuntimeError, "unsafe path"):
            htb_app.restore_export(bad)
        self.assertFalse((self.machines.parent / "escape.txt").exists())
        self.assertFalse((self.machines / "x_box").exists())

    def test_refuses_links(self):
        bad = self._zip({"x_box/x_box_notes/notes.md": "# x", "x_box_report/report.md": "r"},
                        links=["x_box/x_box_logs/session.log"])
        with self.assertRaisesRegex(RuntimeError, "link"):
            htb_app.restore_export(bad)

    def test_refuses_non_exports(self):
        bad = self._zip({"photos/a.jpg": "x", "music/b.mp3": "y"})
        with self.assertRaisesRegex(RuntimeError, "doesn't look like"):
            htb_app.restore_export(bad)

    def test_finds_exports_and_marks_ones_already_here(self):
        archive, _, _ = engine.create_export_archive(self.lab)
        found = {entry["name"]: entry for entry in htb_app.find_export_archives()}
        self.assertIn(Path(archive).name, found)
        self.assertTrue(found[Path(archive).name]["already_here"])

    @unittest.skipUnless(engine.seven_zip_bin(), "7z not installed")
    def test_round_trip_7z(self):
        archive, _, kind = engine.create_export_archive(self.lab, encrypt=True, password="pw-123")
        self.assertEqual(kind, "7z")
        outside = Path(self.tmp.name) / Path(archive).name
        shutil.move(archive, outside)
        shutil.rmtree(self.lab)
        with self.assertRaisesRegex(RuntimeError, "Wrong 7z password"):
            htb_app.restore_export(outside, password="nope")
        htb_app.restore_export(outside, password="pw-123")
        self.assertEqual(engine.notes_file(self.machines / "s77_lame").read_text(encoding="utf-8"), self.notes_before)

    def test_notes_header(self):
        header = htb_app.parse_notes_header("# Box\n\nStudent ID: a1\nMachine: Box\nTarget: 10.0.0.1\nAssigned Port: None\n")
        self.assertEqual(header, {"student_id": "a1", "machine_name": "Box", "target_ip": "10.0.0.1", "target_port": "None"})


class TerminalStateTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.log = Path(self.tmp.name) / "lab" / "logs" / "terminal2_session.log"
        self.log.parent.mkdir(parents=True)
        self.log.write_text("x", encoding="utf-8")

    def tearDown(self):
        self.tmp.cleanup()

    def test_unknown_open_then_closed(self):
        self.assertIsNone(htb_app.terminal_open_state(self.log))
        lib = str(Path(htb_app.__file__).resolve().parent)
        code = (
            "import sys,time; sys.path.insert(0, %r); import htb_app; "
            "print(htb_app.hold_terminal_lock(%r), flush=True); time.sleep(30)" % (lib, str(self.log))
        )
        proc = subprocess.Popen([sys.executable, "-c", code], stdout=subprocess.PIPE, text=True)
        try:
            self.assertEqual(proc.stdout.readline().strip(), "True")
            self.assertTrue(htb_app.terminal_open_state(self.log))
        finally:
            proc.kill()
            proc.wait()
        self.assertFalse(htb_app.terminal_open_state(self.log))

    def test_reopen_refuses_other_files(self):
        saved = htb_app.STATE["workspace"]
        htb_app.STATE["workspace"] = self.log.parent.parent
        try:
            with self.assertRaisesRegex(RuntimeError, "Only terminal logs"):
                htb_app.reopen_terminal("nmap_scan.txt")
            with self.assertRaisesRegex(RuntimeError, "Only terminal logs"):
                htb_app.reopen_terminal("../../etc/passwd")
            answer = htb_app.reopen_terminal("terminal2_session.log")
            self.assertTrue(answer.get("needs_confirm"))
        finally:
            htb_app.STATE["workspace"] = saved


if __name__ == "__main__":
    unittest.main()
