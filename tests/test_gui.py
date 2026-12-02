#!/usr/bin/env python3
"""GUI smoke test for Porag Codes.

Needs an X display; in CI it runs under `xvfb-run -a`. Without a display the
whole suite is skipped so the file is still safe to run anywhere:

    python3 tests/test_gui.py            # on your desktop
    xvfb-run -a python3 tests/test_gui.py # headless machine
"""

import os
import sys
import tempfile
import time
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "src"))

import tkinter as tk  # noqa: E402

DISPLAY_OK = True
try:
    _probe = tk.Tk()
    _probe.destroy()
except Exception:
    DISPLAY_OK = False

import poragcodes as pc  # noqa: E402


@unittest.skipUnless(DISPLAY_OK, "no X display available — run under xvfb-run")
class TestEditorWindow(unittest.TestCase):
    def setUp(self):
        self.app = pc.App()
        self.app.update()
        # a fresh untitled pane is "plain text"; use Python so keyword
        # completion, comments and highlighting have rules to apply
        self.pane = self.app.new_file(lang="python")
        self.app.update()

    def tearDown(self):
        for pane in self.app.panes():
            pane.dirty = False
        try:
            self.app.destroy()
        except Exception:
            pass

    def pump(self, seconds=0.4):
        end = time.time() + seconds
        while time.time() < end:
            self.app.update()
            time.sleep(0.02)

    def test_window_and_pane_exist(self):
        self.assertIsNotNone(self.pane)
        self.assertIn(pc.APP_NAME, self.app.title())
        self.assertTrue(self.pane.text.winfo_exists())

    def test_highlighting_colours_code(self):
        self.pane.text.insert("1.0", "def f(x):\n    return x  # note\n")
        self.pane.highlight_visible()
        tags = set(self.pane.text.tag_names())
        self.assertIn("keyword", tags)
        self.assertIn("comment", tags)

    def test_theme_toggle(self):
        first = self.app.theme_key
        self.app.set_theme("light")
        self.assertEqual(self.app.theme_key, "light")
        self.app.set_theme("black")
        self.assertEqual(self.app.theme_key, "black")
        self.assertIn(first, pc.THEMES)

    def test_autocomplete_offers_print(self):
        self.pane.text.insert("1.0", "    pri")
        self.pane.text.mark_set("insert", "1.7")   # right after "pri"
        self.app.update()
        self.app.show_completion(self.pane, force=True)
        self.app.update()
        try:
            names = [item[0] for item in self.app.completion.items]
            self.assertIn("print", names)
        finally:
            self.app.hide_completion()

    def test_auto_pair_and_comment_toggle(self):
        self.pane.text.insert("1.0", "x = ")
        self.pane.text.mark_set("insert", "1.5")
        self.pane._on_key_press(type("E", (), {"char": "("})())
        self.assertEqual(self.pane.text.get("1.4", "1.6"), "()")
        self.pane.text.mark_set("insert", "1.0")
        self.pane.toggle_comment()
        self.assertTrue(self.pane.text.get("1.0", "1.end").lstrip().startswith("#"))
        self.pane.toggle_comment()
        self.assertFalse(self.pane.text.get("1.0", "1.end").lstrip().startswith("#"))

    def press_backspace(self, text, cursor):
        """Put `text` in the buffer, place the cursor, press BackSpace once."""
        t = self.pane.text
        t.delete("1.0", "end")
        t.insert("1.0", text)
        t.mark_set("insert", cursor)   # Tk columns are 0-based
        t.edit_modified(False)
        handled = self.pane._on_backspace(
            type("Event", (), {"keysym": "BackSpace", "char": "\b"})())
        self.app.update()
        return t.get("1.0", "end-1c"), handled

    def test_backspace_in_plain_text(self):
        # returns None so Tk does the normal single-character delete
        _, handled = self.press_backspace("abc", "1.3")
        self.assertIsNone(handled)

    def test_backspace_jumps_back_one_tab_stop(self):
        """Regression: a 4-space auto-indent used to swallow BackSpace."""
        cases = [
            ("    ", "1.4", ""),          # a whole indent level -> gone
            ("        ", "1.8", "    "),  # two levels -> one left
            ("      ", "1.6", "    "),    # 6 spaces -> snaps to column 4
            ("  ", "1.2", ""),            # less than a tab -> all gone
            ("        x", "1.8", "    x"),  # keeps the text after the cursor
        ]
        for text, cursor, expected in cases:
            with self.subTest(text=text, cursor=cursor):
                got, handled = self.press_backspace(text, cursor)
                self.assertEqual(got, expected)
                self.assertEqual(handled, "break")

    def test_backspace_removes_closing_auto_pair(self):
        got, handled = self.press_backspace("x = ()", "1.5")
        self.assertEqual(got, "x = (")
        self.assertEqual(handled, "break")

    def test_save_and_reload(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = os.path.join(tmp, "hello.py")
            self.pane.text.insert("1.0", "print('hi')\n")
            self.assertTrue(self.pane.save_to(path))
            self.assertTrue(os.path.getsize(path) > 0)
            self.assertFalse(self.pane.dirty)
            other = self.app.new_file()
            self.assertTrue(other.load_file(path))
            self.assertIn("print('hi')", other.text.get("1.0", "end"))

    def test_run_python_file(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = os.path.join(tmp, "run_me.py")
            with open(path, "w", encoding="utf-8") as fh:
                fh.write("print('hello from the run panel')\n")
            pane = self.app.open_file(path)
            self.app.update()
            self.app.run_current()
            end = time.time() + 20
            while time.time() < end:
                self.app.update()
                time.sleep(0.05)
                if "exit code" in self.app.output.get("1.0", "end"):
                    break
            out = self.app.output.get("1.0", "end")
            self.assertIn("hello from the run panel", out)
            self.assertIn("exit code 0", out)
            self.assertIsNotNone(pane)


if __name__ == "__main__":
    unittest.main(verbosity=2)
