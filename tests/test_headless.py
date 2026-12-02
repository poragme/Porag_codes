#!/usr/bin/env python3
"""Headless tests for Porag Codes — run with:  python3 tests/test_headless.py

No display is needed: only the parts of the editor that do not create Tk widgets
are exercised here (language scanners, path detection, config, packaging).
"""

import os
import re
import sys
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "src"))

# The editor imports tkinter at module level, so the tests need it too.
# Ubuntu/Debian: sudo apt install python3-tk
try:
    import tkinter  # noqa: F401
except ImportError:
    raise SystemExit(
        "error: tkinter is not installed — run: sudo apt install python3-tk "
        "(CI: the workflow installs python3-tk in 'Install test prerequisites')")

import poragcodes as pc  # noqa: E402


class TestLanguages(unittest.TestCase):
    def test_all_languages_build_a_scanner(self):
        """Every language must compile its regex and tag something."""
        for key, lang in pc.LANGUAGES.items():
            with self.subTest(language=key):
                scanner, tagmap = pc._build_scanner(lang)
                self.assertTrue(tagmap, "no rules for %s" % key)
                # a scanner must not blow up on realistic text
                scanner.findall("if x == 1: pass  # note\n/* c */ <tag a='b'>\n")

    def test_common_languages_tag_keywords(self):
        samples = {
            "python": ("def f():\n    return None\n", "keyword"),
            "javascript": ("function f() { return null; }\n", "keyword"),
            "c": ("int main(void) { return 0; }\n", "type"),
            "cpp": ("class A {};\n", "keyword"),
            "java": ("public class A {}\n", "keyword"),
            "go": ("func main() {}\n", "keyword"),
            "rust": ("fn main() {}\n", "keyword"),
            "csharp": ("class P { static void Main() {} }\n", "keyword"),
            "ruby": ("def hi; end\n", "keyword"),
            "php": ("<?php echo 1; ?>\n", "keyword"),
            "pascal": ("begin end.\n", "keyword"),
            "shell": ("if true; then echo ok; fi\n", "keyword"),
            "sql": ("SELECT * FROM t;\n", "keyword"),
            "html": ("<div class='x'>hi</div>\n", "tag"),
            "css": (".a { color: red; }\n", "builtin"),
            "markdown": ("# Title\n", "heading"),
            "json": ('{"a": 1}\n', "number"),
        }
        for key, (text, expected_tag) in samples.items():
            with self.subTest(language=key):
                scanner, tagmap = pc._build_scanner(pc.LANGUAGES[key])
                tags = {tagmap[m.lastgroup] for m in scanner.finditer(text)}
                # markdown/json/... use different rule names, so be generous
                self.assertTrue(tags, "%s tagged nothing for %r" % (key, text))
                if expected_tag in ("keyword", "type", "tag", "heading", "builtin"):
                    self.assertIn(expected_tag, tags, "%s: %r -> %s" % (key, text, tags))

    def test_every_language_has_name_and_extensions(self):
        for key, lang in pc.LANGUAGES.items():
            with self.subTest(language=key):
                self.assertTrue(lang["name"])
                self.assertIsInstance(lang["exts"], list)

    def test_comment_markers_present_for_code_languages(self):
        for key in ("python", "c", "cpp", "java", "go", "rust", "javascript", "shell"):
            with self.subTest(language=key):
                self.assertTrue(pc.LANGUAGES[key]["line_comment"],
                                "%s has no line comment marker" % key)


class TestPathDetection(unittest.TestCase):
    def test_known_extensions(self):
        cases = {
            "main.py": "python", "index.html": "html", "app.c": "c", "app.cpp": "cpp",
            "Main.java": "java", "prog.cs": "csharp", "main.go": "go", "lib.rs": "rust",
            "script.rb": "ruby", "x.pl": "perl", "x.php": "php", "x.pas": "pascal",
            "x.lua": "lua", "x.sh": "shell", "q.sql": "sql", "README.md": "markdown",
            "conf.yaml": "yaml", "Cargo.toml": "toml", "data.json": "json",
        }
        for filename, expected in cases.items():
            with self.subTest(file=filename):
                self.assertEqual(pc.language_for_path(filename)["key"], expected)

    def test_special_names(self):
        self.assertEqual(pc.language_for_path("Makefile")["key"], "makefile")
        self.assertEqual(pc.language_for_path("/home/me/.bashrc")["key"], "shell")

    def test_unknown_falls_back_to_text(self):
        self.assertEqual(pc.language_for_path("file.unknownext")["key"], "text")
        self.assertEqual(pc.language_for_path(None)["key"], "text")


class TestConfig(unittest.TestCase):
    def test_defaults_are_sane(self):
        for key in ("theme", "font_size", "tab_width", "autocomplete", "auto_pairs"):
            self.assertIn(key, pc.DEFAULT_CONFIG)
        self.assertIn(pc.DEFAULT_CONFIG["theme"], pc.THEMES)
        self.assertGreaterEqual(pc.DEFAULT_CONFIG["font_size"], 8)

    def test_both_themes_define_every_tag(self):
        base = set(pc.THEMES["black"]["syntax"])
        for name, theme in pc.THEMES.items():
            with self.subTest(theme=name):
                self.assertEqual(set(theme["syntax"]), base)
                for key in ("bg", "fg", "caret", "sel", "accent", "gutter_bg"):
                    self.assertIn(key, theme)


class TestProjectMetadata(unittest.TestCase):
    def test_version_is_semver(self):
        self.assertRegex(pc.APP_VERSION, r"^\d+\.\d+\.\d+$")

    def test_identity(self):
        self.assertEqual(pc.APP_NAME, "Porag Codes")
        self.assertEqual(pc.APP_VENDOR, "Porag Apps")

    def test_changelog_documents_current_version(self):
        changelog = os.path.join(ROOT, "CHANGELOG.md")
        with open(changelog, encoding="utf-8") as fh:
            text = fh.read()
        self.assertIn("## [%s]" % pc.APP_VERSION, text,
                      "CHANGELOG.md has no entry for %s" % pc.APP_VERSION)

    def test_desktop_entry_matches_binary(self):
        with open(os.path.join(ROOT, "packaging", "porag-codes.desktop"), encoding="utf-8") as fh:
            desktop = fh.read()
        self.assertIn("Exec=poragcodes", desktop)
        self.assertIn("Name=Porag Codes", desktop)
        self.assertIn("Icon=porag-codes", desktop)

    def test_launcher_points_at_installed_path(self):
        with open(os.path.join(ROOT, "packaging", "poragcodes.launcher"), encoding="utf-8") as fh:
            launcher = fh.read()
        self.assertIn("/usr/lib/porag-codes/poragcodes.py", launcher)

    def test_license_is_mit(self):
        with open(os.path.join(ROOT, "LICENSE"), encoding="utf-8") as fh:
            self.assertIn("MIT License", fh.read())

    def test_readme_shows_screenshots(self):
        with open(os.path.join(ROOT, "README.md"), encoding="utf-8") as fh:
            readme = fh.read()
        shots = re.findall(r"docs/screenshots/[\w.-]+\.png", readme)
        self.assertTrue(shots, "README does not reference any screenshot")
        for shot in set(shots):
            self.assertTrue(os.path.exists(os.path.join(ROOT, shot)), "missing %s" % shot)


if __name__ == "__main__":
    unittest.main(verbosity=2)
