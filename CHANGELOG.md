# Changelog

All notable changes to **Porag Codes** are documented here.
The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/)
and this project adheres to [Semantic Versioning](https://semver.org/).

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
