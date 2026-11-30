# Contributing to Porag Codes

Thanks for taking the time to help! This project is deliberately small, so the rules are short.

## Ground rules

1. **Standard library only.** The editor must keep running on a bare `python3` + `python3-tk`
   install. No pip dependencies, no vendored wheels, no network calls at runtime.
2. **One file.** All application code lives in `src/poragcodes.py`. New features belong there, not
   in a second module.
3. **Tkinter only.** No GTK/Qt bindings — the whole point is that it runs everywhere Python does.
4. **It must stay fast.** Startup under a second, no blocking work on the UI thread. Long jobs go
   through `subprocess` + a reader thread + `after()` polling (see `run_current`).

## Getting started

```bash
git clone https://github.com/poragme/Porag_codes.git
cd Porag_codes
sudo apt install python3-tk          # Debian/Ubuntu
make run                             # or: python3 src/poragcodes.py
```

Nice first contributions:

- a language that is missing (one `add_lang(...)` call) — see below
- more snippets for an existing language
- a bug report with the exact steps to reproduce

## Adding a language

Everything is driven by one call near the top of `src/poragcodes.py`:

```python
add_lang(
    "zig", "Zig", ["zig"],                       # key, display name, file extensions
    line_comment="//",
    keywords=_w("const var fn pub export struct enum if else while for return"),
    builtins=_w("@import std debug print"),
    types=_w("i8 i16 i32 i64 u8 u16 u32 u64 usize isize f32 f64 bool void"),
    constants=_w("true false null undefined"),
    extra=[("function", r"(?<=\bfn\s)\w+")],
    runner=["zig", "run"],
)
```

Syntax highlighting, autocomplete, comment toggling, indentation and the Language menu all pick it
up automatically. Test it by opening a real file of that language and checking:

- keywords / strings / comments / numbers are coloured
- `Ctrl+/` toggles the right comment marker
- autocomplete suggests keywords after typing two letters
- `F5` runs it if the toolchain is installed (otherwise you get a clear message)

## Style

- PEP 8, 4 spaces, lines under ~100 characters, `snake_case`.
- Docstrings for anything non-obvious; comment *why*, not *what*.
- Keep user-facing strings short and friendly; permission/toolchain problems should always say what
  to do next.

## Testing before you open a PR

```bash
make lint                            # python -m py_compile + pyflakes
make test                            # unit tests, no display needed
make gui-test                        # GUI smoke test (needs xvfb-run)
python3 src/poragcodes.py            # click through the menus
./build_deb.sh                       # the package must still build
sudo apt install ./porag-codes_*_all.deb   # and install
```

If you touched the Run panel, check a program that reads input:

```python
name = input("Name: ")
print("hello", name)
```

If you touched highlighting, check at least Python, C and HTML.

## Pull requests

- one topic per PR, with a short "what / why" description
- mention the version bump if user-visible (`APP_VERSION` in `src/poragcodes.py`)
- add a line to `CHANGELOG.md` under an `## [Unreleased]` heading
- screenshots are very welcome for UI changes

Bug reports are even more welcome than PRs — please include your distro, Python and Tk version
(`poragcodes --version`, `python3 -c "import tkinter;print(tkinter.TkVersion)"`) and the exact
steps.

By contributing you agree that your work is released under the [MIT License](LICENSE).
