# Porag Codes 2.0.1

**A lightweight code editor for Linux — published by Porag Apps.**

Porag Codes is a single-file Python 3 + Tkinter application: no Electron, no
web runtime, ~70 KB installed, opens in well under a second and idles at a
few tens of megabytes of RAM.

## Languages

Python, HTML5/HTML, XML/SVG, CSS/SCSS, JavaScript/TypeScript, JSON, Java,
C, C++, C#, Go, Rust, Ruby, Perl, PHP, Pascal, Lua, Shell/Bash, SQL,
Markdown, YAML, TOML/INI, Makefile, Diff, plain text — plus a Language menu
so you can force any of them on an untitled buffer.

## Features

* Tabs, line numbers, current-line highlight, bracket matching
* Live autocomplete: language keywords, builtins, types, snippets and every
  word already in the buffer (Ctrl+Space to force, Enter/Tab to accept)
* Smart auto-indent, auto-closing brackets and quotes, block indent/outdent,
  duplicate/move line, toggle comment
* Find & Replace with regular expressions, whole-word and in-selection modes
* **Black** and **Light** themes (Ctrl+T), font zoom (Ctrl+ + / - / 0)
* Run the current file with **F5** — Python, C, C++, Go, Rust, Java, Bash,
  Node, Ruby, Perl, PHP, Pascal, Lua — output streams into a panel, with
  Stop (Shift+F5) and “Run in Terminal”
* **Interactive input**: the output panel has an input line, so `input()` /
  `scanf()` / `readline()` work — type an answer, press Enter, the program
  continues (prompts appear immediately, without waiting for a newline)
* Clear permission handling: if a file or folder is root-owned or read-only,
  Porag Codes explains it and shows the exact `chown` command to copy
* Remembers theme, font, recent files and window size in
  `~/.config/porag-codes/config.json` (settings from Code.in are imported)

Run `poragcodes --help`, or press **F1** inside the editor for the full
shortcut list.

## Install

    sudo apt install ./porag-codes_2.0.1_all.deb

or

    sudo dpkg -i porag-codes_2.0.1_all.deb && sudo apt -f install

Then launch **Porag Codes** from your application menu, or run
`poragcodes file.py` in a terminal.

Requires `python3` and `python3-tk`. Compilers/interpreters are only needed
for the Run feature of the matching language.

## Uninstall

    sudo apt remove porag-codes

## Licence

MIT — © 2026 Porag Apps
