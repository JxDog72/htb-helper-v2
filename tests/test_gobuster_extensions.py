"""Gobuster dir optional file extensions (-x)."""

import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "htb_app_lib"))

import htb_app
import htb_helper as engine


WORDLIST = "/opt/useful/seclists/Discovery/Web-Content/raft-small-words.txt"
URL = "http://10.10.10.10/"


def dir_tool():
    return {"kind": "gobuster", "mode": "dir", "bin": "gobuster"}


def config():
    return {"target_ip": "10.10.10.10", "target_port": 80}


class NormalizeGobusterExtensionsTest(unittest.TestCase):
    def test_blank_values_produce_no_extension_list(self):
        for raw in (None, "", "   ", ",", ", ,", "\n\t"):
            self.assertEqual(engine.normalize_gobuster_extensions(raw), "")

    def test_dotted_comma_list_is_kept(self):
        self.assertEqual(
            engine.normalize_gobuster_extensions(".db,.txt,.html"),
            ".db,.txt,.html",
        )

    def test_missing_dots_and_stray_spaces_are_cleaned(self):
        self.assertEqual(
            engine.normalize_gobuster_extensions(" db, txt , .html "),
            ".db,.txt,.html",
        )

    def test_space_separated_list_is_accepted(self):
        self.assertEqual(
            engine.normalize_gobuster_extensions("db txt html"),
            ".db,.txt,.html",
        )

    def test_star_prefix_is_stripped(self):
        self.assertEqual(
            engine.normalize_gobuster_extensions("*.php, *.html"),
            ".php,.html",
        )

    def test_exact_duplicates_are_dropped_and_case_is_kept(self):
        self.assertEqual(
            engine.normalize_gobuster_extensions(".db,.db,.txt,.DB"),
            ".db,.txt,.DB",
        )

    def test_compound_extension_keeps_its_internal_dot(self):
        self.assertEqual(engine.normalize_gobuster_extensions("tar.gz"), ".tar.gz")

    def test_unsafe_tokens_are_rejected(self):
        for raw in ("db;id", ".db, ../etc", "php html!", "a,b/c"):
            with self.assertRaises(ValueError):
                engine.normalize_gobuster_extensions(raw)


class GobusterExtensionArgsTest(unittest.TestCase):
    def test_dir_mode_returns_x_flag(self):
        self.assertEqual(
            engine.gobuster_extension_args("dir", "db, txt, html"),
            ["-x", ".db,.txt,.html"],
        )

    def test_blank_returns_no_args(self):
        self.assertEqual(engine.gobuster_extension_args("dir", "  ,  "), [])

    def test_other_modes_ignore_extensions(self):
        self.assertEqual(engine.gobuster_extension_args("vhost", ".php"), [])
        self.assertEqual(engine.gobuster_extension_args("dns", ".php"), [])


class BuildGobusterCommandTest(unittest.TestCase):
    def test_blank_extensions_omit_x_flag(self):
        command = htb_app.build_command(
            dir_tool(),
            {"url": URL, "wordlist": WORDLIST, "extensions": ""},
            "",
            config(),
        )
        self.assertEqual(
            command,
            ["gobuster", "dir", "-u", URL, "-w", WORDLIST],
        )

    def test_missing_extensions_field_matches_todays_command(self):
        command = htb_app.build_command(
            dir_tool(),
            {"url": URL, "wordlist": WORDLIST},
            "",
            config(),
        )
        self.assertNotIn("-x", command)
        self.assertEqual(command[:6], ["gobuster", "dir", "-u", URL, "-w", WORDLIST])

    def test_extensions_append_clean_x_flag(self):
        command = htb_app.build_command(
            dir_tool(),
            {"url": URL, "wordlist": WORDLIST, "extensions": " .db, txt , .html "},
            "",
            config(),
        )
        self.assertEqual(
            command,
            ["gobuster", "dir", "-u", URL, "-w", WORDLIST, "-x", ".db,.txt,.html"],
        )

    def test_extra_arguments_stay_after_x(self):
        command = htb_app.build_command(
            dir_tool(),
            {"url": URL, "wordlist": WORDLIST, "extensions": ".php"},
            "-t 20",
            config(),
        )
        self.assertEqual(command[-4:], ["-x", ".php", "-t", "20"])

    def test_vhost_does_not_gain_x(self):
        tool = dir_tool()
        tool["mode"] = "vhost"
        command = htb_app.build_command(
            tool,
            {"url": URL, "wordlist": WORDLIST, "extensions": ".php"},
            "",
            config(),
        )
        self.assertNotIn("-x", command)

    def test_invalid_extensions_raise(self):
        with self.assertRaises(RuntimeError):
            htb_app.build_command(
                dir_tool(),
                {"url": URL, "wordlist": WORDLIST, "extensions": "php;id"},
                "",
                config(),
            )

    def test_gobuster_dir_form_has_optional_extensions_field(self):
        _, tool = htb_app.find_tool("gobuster-dir")
        names = [field["name"] for field in tool["fields"]]
        self.assertIn("extensions", names)
        extensions = next(field for field in tool["fields"] if field["name"] == "extensions")
        self.assertFalse(extensions.get("default"))
        _, vhost = htb_app.find_tool("gobuster-vhost")
        vhost_names = [field["name"] for field in vhost.get("fields") or []]
        self.assertNotIn("extensions", vhost_names)


if __name__ == "__main__":
    unittest.main()
