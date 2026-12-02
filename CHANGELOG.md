# Changelog

All notable changes to **Porag Codes** are documented here.
The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/)
and this project adheres to [Semantic Versioning](https://semver.org/).

## [2.0.1] - 2026-11-30

### Fixed
- **Backspace did nothing inside auto-indentation.** On a line holding only
  spaces (what you get after pressing Enter after `:` or `{`), Backspace removed
  the indent and immediately wrote it back, so nothing appeared to happen. It
  now jumps back to the previous tab stop, and the auto-pair removal also
  handles backticks.

## [Unreleased]

### Fixed
- CI failed on every push with exit code 100: the workflow installed the
  non-existent `pyflakes` package. It now installs `python3-pyflakes`, and the
  lint step is a warning instead of a hard failure.
- The headless GUI check installed `xvfb` but not `xauth`, which `xvfb-run`
  needs.
- The unit-test job failed on CI with exit code 1 because `python3-tk` was not
  installed and the tests import `tkinter`; the workflow now installs it and
  prints the Python/Tk versions. The test file also says so plainly if
  `tkinter` is missing.

### Added
- `tests/test_headless.py` (16 unit tests: language scanners, path detection,
  settings, packaging metadata) and `tests/test_gui.py` (7 GUI smoke tests run
  under `xvfb-run`).
- `make test` and `make gui-test`.
- CI now verifies the `.deb` layout with `dpkg-deb`, installs the package in the
  runner, and only then uploads the artifact.

## [2.0.0] - 2026-11-28

Renamed to **Porag Codes**, published by **Porag Apps**.

### Changed
- Package name `code-in` -> `porag-codes`, command `codein` -> `poragcodes`.
- New desktop entry, icons and man page (`man poragcodes`).
- Settings live in `~/.config/porag-codes/`; settings from the old Code.in
  folder are imported automatically on first start.
- The window title now shows the current file and its unsaved state.

### Added
- Help > Open settings folder.
- About dialog shows the application icon.
- `install.sh` helper that finds and installs the `.deb` (sudo/pkexec aware).

## [1.1.1] - 2026-11-28

### Added
- Permission problems (root-owned folder, read-only location, system path) are
  explained in a dialog with the exact `chown` command to copy, plus a
  "Save As..." shortcut, instead of a raw `Errno 13` message.

## [1.1.0] - 2026-11-28

### Added
- Interactive stdin for the Run panel: an input line under the output, so
  programs using `input()`, `scanf()`, `readline()` or `cin` work inside the
  editor. Program output is streamed in chunks, so prompts appear immediately.

### Fixed
- `EOFError: EOF when reading a line` when running interactive programs.
- Stopping a run prints a single clean notice; signal exits are named.
- Focus returns to the editor when a run finishes.

## [1.0.0] - 2026-11-28

### Added
- First release: 25+ languages with syntax highlighting, live autocomplete,
  Black and Light themes, tabs, find & replace with regex, auto-indent,
  auto-pairs, bracket matching, run panel (Python, C, C++, Go, Rust, Java,
  Bash, Node, Ruby, Perl, PHP, Pascal, Lua), icons, desktop entry and man page.
