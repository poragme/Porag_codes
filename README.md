# Porag Codes

**A fast, lightweight code editor for Linux — one Python file, no Electron, no nonsense.**

[![License: MIT](https://img.shields.io/badge/license-MIT-blue.svg)](LICENSE)
[![Python](https://img.shields.io/badge/python-3.8%2B-3776ab.svg)](https://www.python.org/)
[![Platform](https://img.shields.io/badge/platform-Linux-2b2b2b.svg)](#install)
[![Package](https://img.shields.io/badge/deb-porag--codes-A80030.svg)](#install)
[![PRs welcome](https://img.shields.io/badge/PRs-welcome-brightgreen.svg)](CONTRIBUTING.md)

Porag Codes is a single-file Python 3 + Tkinter editor: about **70 KB installed**, starts in well
under a second, and idles at a few tens of megabytes of RAM. It gives you tabs, syntax highlighting
for 25+ languages, live autocomplete, Black/Light themes, and one-keystroke running of your code in
an embedded panel that also accepts keyboard input.

![Porag Codes, Black theme](docs/screenshots/01-dark-python.png)

---

## Features

- **Tabs** with unsaved-change markers, per-tab language, right-click tab menu
- **Syntax highlighting** for 25+ languages — compiled regex scanners, redrawn as you type
- **Live autocomplete** — keywords, builtins, types, constants, snippets and every word already in
  your buffer. Opens as you type, `Ctrl+Space` to force, `↑`/`↓` to move, `Enter`/`Tab` to accept
- **Black and Light themes** — `Ctrl+T`, nothing to configure
- **Find & Replace** with regex, match-case, whole-word and in-selection modes; every match highlighted
- **Smart editing** — auto-indent, auto-closing brackets and quotes, block indent/outdent,
  duplicate line, move line, toggle comment
- **Line numbers**, current-line highlight, bracket matching, go-to-line, font zoom, word wrap
- **Run panel** (`F5`) with **interactive input** — Python, C, C++, Go, Rust, Java, Bash, Node,
  Ruby, Perl, PHP, Pascal, Lua. Output streams live, prompts appear instantly, `Shift+F5` stops the
  process group, and *Run in Terminal* is one click away
- **Friendly errors** — a root-owned file or read-only folder is explained with the exact `chown`
  command to copy, not a raw `Errno 13`
- Remembers theme, font, wrap, recent files and window geometry in
  `~/.config/porag-codes/config.json`
- Pure standard library: **no pip packages, no runtime downloads**

## Languages

| | | | |
|---|---|---|---|
| Python | HTML5 / HTML | XML / SVG | CSS / SCSS / Less |
| JavaScript / TypeScript | JSON | Java | C |
| C++ | C# | Go | Rust |
| Ruby | Perl | PHP | Pascal |
| Lua | Shell / Bash | SQL | Markdown |
| YAML | TOML / INI | Makefile | Diff |
| Plain text | | | |

The **Language** menu can force any of them onto an untitled buffer, and unknown extensions fall
back to plain text.

## Install

### Debian / Ubuntu / Linux Mint / Pop!\_OS / Kali / LMDE / Zorin

Grab the `.deb` straight from the latest release:

```bash
wget https://github.com/poragme/Porag_codes/releases/latest/download/porag-codes_2.0.1_all.deb
sudo apt install ./porag-codes_2.0.1_all.deb
```

Or download any version from [Releases](../../releases) and install it the same way
(`sudo apt install ./porag-codes_*_all.deb`), or build it yourself — see below.

`apt` pulls in `python3-tk` automatically. With plain dpkg use
`sudo dpkg -i … && sudo apt -f install`.

Launch **Porag Codes** from your application menu, or from a terminal:

```bash
poragcodes                 # empty buffer
poragcodes main.py         # open a file
poragcodes main.py:42      # open at line 42
```

Uninstall with `sudo apt remove porag-codes`.

### Run straight from the source tree (any distro)

```bash
git clone https://github.com/poragme/Porag_codes.git
cd Porag_codes
python3 src/poragcodes.py            # needs python3 + python3-tk
```

### Build the .deb

```bash
sudo apt install dpkg-dev python3-tk         # build prerequisites
./build_deb.sh                               # -> porag-codes_<version>_all.deb
sudo apt install ./porag-codes_*_all.deb
```

The version number is read from `APP_VERSION` in `src/poragcodes.py`, so a release is a one-line
change plus a tag.

## Keyboard shortcuts

| Action | Keys | Action | Keys |
|---|---|---|---|
| New / Open / Save | `Ctrl+N` `Ctrl+O` `Ctrl+S` | Save as | `Ctrl+Shift+S` |
| Close tab / Quit | `Ctrl+W` `Ctrl+Q` | Next tab | `Ctrl+Tab` |
| Undo / Redo | `Ctrl+Z` `Ctrl+Y` | Select all | `Ctrl+A` |
| Duplicate line | `Ctrl+D` | Delete line | `Ctrl+Shift+K` |
| Toggle comment | `Ctrl+/` | Move line | `Alt+↑` `Alt+↓` |
| Indent / Outdent | `Tab` `Shift+Tab` | Autocomplete | `Ctrl+Space` |
| Find / Replace | `Ctrl+F` `Ctrl+H` | Next / prev match | `F3` `Shift+F3` |
| Go to line | `Ctrl+G` | Theme Black/Light | `Ctrl+T` |
| Zoom in / out / reset | `Ctrl++` `Ctrl+-` `Ctrl+0` | Output panel | `Ctrl+J` |
| Run file / Stop | `F5` `Shift+F5` | Full screen | `F11` |

`F1` shows this list inside the editor.

## Screenshots

| Light theme | Autocomplete |
|---|---|
| ![Light theme](docs/screenshots/04-light-python.png) | ![Autocomplete](docs/screenshots/02-autocomplete.png) |

| Run panel with input | Find & Replace |
|---|---|
| ![Run panel](docs/screenshots/10-interactive-input.png) | ![Find](docs/screenshots/05-find-replace-light.png) |

| C | HTML5 | Markdown |
|---|---|---|
| ![C](docs/screenshots/06-c-dark.png) | ![HTML](docs/screenshots/07-html-dark.png) | ![Markdown](docs/screenshots/08-markdown-dark.png) |

More in [`docs/screenshots/`](docs/screenshots).

## Project layout

```
src/poragcodes.py          the whole editor (single file, standard library only)
assets/                    icon PNGs (32-512 px) + scalable SVG
packaging/                 .desktop entry, launcher, man page, package README
tools/make_icon.py         regenerates the icon set
build_deb.sh               builds the .deb (reads the version from APP_VERSION)
install.sh                 finds a built .deb and installs it (sudo/pkexec aware)
docs/screenshots/          screenshots used by this README
tests/                     unit tests (headless) + GUI smoke test (xvfb-run)
.github/workflows/         CI: lint, tests, build the .deb, attach it to releases
```

## Development

```bash
make run          # run from source
make lint         # byte-compile + pyflakes
make test         # headless unit tests (no display needed)
make gui-test     # GUI smoke test under xvfb-run
make icons        # rebuild the icon set
make deb          # build the .deb
```

The editor is intentionally one file with **no third-party imports** — please keep it that way.
Adding a language means one `add_lang(...)` call with keywords, types and string delimiters; the
highlighter, autocomplete and indent rules all pick it up automatically. See
[CONTRIBUTING.md](CONTRIBUTING.md).

## History

This project started life as *Code.in*. Version 2.0.0 renamed it to **Porag Codes**, published by
**Porag Apps**: the package is now `porag-codes`, the command `poragcodes`, and settings from the
old `~/.config/code.in/` are imported automatically. See [CHANGELOG.md](CHANGELOG.md).

## License

[MIT](LICENSE) © 2026 Porag Apps — free to use, modify and redistribute.
