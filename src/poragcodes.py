#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Porag Codes  —  a lightweight code editor for Linux.
Publisher: Porag Apps          Version: 2.0.1          License: MIT (see --license)

Pure Python 3 + Tkinter. No third-party runtime dependencies.

Features
  * Tabs, syntax highlighting for 25+ languages, smart auto-indent, auto-pairs
  * Live autocomplete (keywords, builtins, document words, snippets)
  * Dark ("Black") and Light themes, toggle with Ctrl+T
  * Find / Replace with regex, Go to line, duplicate / move lines, toggle comment
  * Run the current file (Python, C, C++, Go, Rust, Bash, Java, Node, Ruby, Perl, PHP)
    in an embedded output panel, with Stop, and "Run in terminal"
  * Line numbers, current-line highlight, bracket matching, minimap-free (light!)
"""

import codecs
import errno
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import threading
import tkinter as tk
from tkinter import ttk, messagebox, simpledialog, filedialog

APP_NAME = "Porag Codes"
APP_VENDOR = "Porag Apps"
APP_VERSION = "2.0.1"
APP_ID = "porag.codes"
_CONFIG_ROOT = os.environ.get("XDG_CONFIG_HOME") or os.path.expanduser("~/.config")
CONFIG_DIR = os.path.join(_CONFIG_ROOT, "porag-codes")
# the editor used to be called Code.in — keep the user's settings across the rename
_LEGACY_CONFIG_DIR = os.path.join(_CONFIG_ROOT, "code.in")
CONFIG_FILE = os.path.join(CONFIG_DIR, "config.json")
MAX_HIGHLIGHT_LINES = 2500          # above this we only highlight the viewport
MONO_FONTS = ("JetBrains Mono", "Fira Code", "Cascadia Code", "DejaVu Sans Mono",
              "Ubuntu Mono", "Liberation Mono", "Courier New", "TkFixedFont")


# ---------------------------------------------------------------------------
#  Themes
# ---------------------------------------------------------------------------
THEMES = {
    "black": {
        "label": "Black",
        "bg": "#0B0F14",
        "fg": "#C9D5E1",
        "caret": "#4EA1FF",
        "sel": "#22405F",
        "cur_line": "#111A24",
        "gutter_bg": "#080C11",
        "gutter_fg": "#465464",
        "gutter_cur": "#E8EFF7",
        "border": "#1B2430",
        "panel_bg": "#080C11",
        "panel_fg": "#9BA9BA",
        "accent": "#4EA1FF",
        "toolbar_bg": "#080C11",
        "syntax": {
            "keyword": ("#FF7B72", None),
            "builtin": ("#FFA657", None),
            "type": ("#7EE787", None),
            "function": ("#D2A8FF", None),
            "string": ("#A5D6FF", None),
            "number": ("#79C0FF", None),
            "comment": ("#66788C", "italic"),
            "preproc": ("#FF7B72", None),
            "tag": ("#7EE787", None),
            "attr": ("#79C0FF", None),
            "constant": ("#79C0FF", None),
            "heading": ("#4EA1FF", "bold"),
            "entity": ("#FFA657", None),
            "operator": ("#C9D5E1", None),
        },
    },
    "light": {
        "label": "Light",
        "bg": "#FFFFFF",
        "fg": "#1F2328",
        "caret": "#0969DA",
        "sel": "#CFE3FF",
        "cur_line": "#EAF2FB",
        "gutter_bg": "#F6F8FA",
        "gutter_fg": "#9AA4AF",
        "gutter_cur": "#1F2328",
        "border": "#D8DEE4",
        "panel_bg": "#F6F8FA",
        "panel_fg": "#57606A",
        "accent": "#0969DA",
        "toolbar_bg": "#F6F8FA",
        "syntax": {
            "keyword": ("#CF222E", None),
            "builtin": ("#953800", None),
            "type": ("#116329", None),
            "function": ("#8250DF", None),
            "string": ("#0A3069", None),
            "number": ("#0550AE", None),
            "comment": ("#6E7781", "italic"),
            "preproc": ("#CF222E", None),
            "tag": ("#116329", None),
            "attr": ("#0550AE", None),
            "constant": ("#0550AE", None),
            "heading": ("#0969DA", "bold"),
            "entity": ("#953800", None),
            "operator": ("#1F2328", None),
        },
    },
}
TAG_NAMES = list(THEMES["black"]["syntax"].keys())


# ---------------------------------------------------------------------------
#  Language definitions
# ---------------------------------------------------------------------------
def _w(text):
    return text.split()


LANGUAGES = {}


def add_lang(key, name, exts, **kw):
    d = {
        "key": key,
        "name": name,
        "exts": exts,
        "line_comment": kw.get("line_comment"),
        "block_comment": kw.get("block_comment"),
        "strings": kw.get("strings", [('"', '"', False), ("'", "'", False)]),
        "keywords": kw.get("keywords", []),
        "builtins": kw.get("builtins", []),
        "types": kw.get("types", []),
        "constants": kw.get("constants", []),
        "extra": kw.get("extra", []),
        "kind": kw.get("kind", "code"),
        "runner": kw.get("runner"),
        "indent_after": kw.get("indent_after", ("{", "[", "(")),
        "snippets": kw.get("snippets", {}),
        "ignore_case": kw.get("ignore_case", False),
    }
    LANGUAGES[key] = d
    return d


PY_SNIPPETS = {
    "def": "def name(args):\n    pass",
    "class": "class Name:\n    def __init__(self):\n        pass",
    "ifmain": 'if __name__ == "__main__":\n    main()',
    "for": "for item in items:\n    pass",
    "with": "with open(path) as f:\n    pass",
    "try": "try:\n    pass\nexcept Exception as e:\n    raise",
}

add_lang(
    "python", "Python", ["py", "pyw", "pyi", "pyx"],
    line_comment="#",
    strings=[('"""', '"""', True), ("'''", "'''", True), ('"', '"', False), ("'", "'", False)],
    keywords=_w("""False None True and as assert async await break class continue def del
        elif else except finally for from global if import in is lambda nonlocal not or
        pass raise return try while with yield match case"""),
    builtins=_w("""abs all any ascii bin bool bytearray bytes callable chr classmethod compile
        complex delattr dict dir divmod enumerate eval exec filter float format frozenset
        getattr globals hasattr hash help hex id input int isinstance issubclass iter len list
        locals map max memoryview min next object oct open ord pow print property range repr
        reversed round set setattr slice sorted staticmethod str sum super tuple type vars zip
        self cls __init__ __name__ __main__"""),
    types=_w("int str float bool list dict tuple set bytes NoneType"),
    constants=_w("True False None NotImplemented Ellipsis"),
    extra=[("function", r"(?<=def\s)\w+"), ("type", r"(?<=class\s)\w+"),
           ("preproc", r"@[\w.]+")],
    indent_after=("{", "[", "(", ":"),
    runner=["python3", "-u"],
    snippets=PY_SNIPPETS,
)

add_lang(
    "html", "HTML5", ["html", "htm", "xhtml", "shtml", "vue", "svg"],
    kind="markup",
    line_comment=None,
    block_comment=("<!--", "-->"),
    keywords=_w("html head body title meta link script style div span p a img ul ol li table tr td th "
                "form input button select option textarea label header footer nav section article aside "
                "main h1 h2 h3 h4 h5 h6 br hr video audio source canvas iframe template"),
    extra=[],
)

add_lang(
    "xml", "XML", ["xml", "xsd", "xsl", "plist", "config", "qrc"],
    kind="markup", block_comment=("<!--", "-->"),
)

add_lang(
    "css", "CSS", ["css", "scss", "sass", "less"],
    kind="css", block_comment=("/*", "*/"),
    keywords=_w("@media @import @font-face @keyframes @supports @charset !important"),
    extra=[],
)

add_lang(
    "javascript", "JavaScript", ["js", "mjs", "cjs", "jsx", "ts", "tsx"],
    line_comment="//", block_comment=("/*", "*/"),
    strings=[('"', '"', False), ("'", "'", False), ("`", "`", True)],
    keywords=_w("""async await break case catch class const continue debugger default delete do
        else export extends finally for from function get if import in instanceof let new of
        return set static super switch this throw try typeof var void while with yield"""),
    builtins=_w("""console document window Math JSON Object Array String Number Boolean Promise
        Map Set Date RegExp Error require module exports process fetch localStorage"""),
    types=_w("any number string boolean void never unknown object symbol bigint"),
    constants=_w("true false null undefined NaN Infinity"),
    extra=[("function", r"\b[A-Za-z_$][\w$]*(?=\s*\()"), ("preproc", r"@[\w$]+")],
    runner=["node"],
)

add_lang(
    "json", "JSON", ["json", "jsonc", "geojson", "webmanifest"],
    kind="config", constants=_w("true false null"),
)

add_lang(
    "java", "Java", ["java"],
    line_comment="//", block_comment=("/*", "*/"),
    keywords=_w("""abstract assert break case catch class const continue default do else enum
        extends final finally for goto if implements import instanceof interface native new
        package private protected public return static strictfp super switch synchronized this
        throw throws transient try var void volatile while record sealed permits yield"""),
    builtins=_w("System out println printf String Integer Double Long Object Arrays List Map Set "
                "ArrayList HashMap Scanner Math Character Boolean Exception Thread Runnable"),
    constants=_w("true false null this super"),
    extra=[("type", r"\b[A-Z][A-Za-z0-9_]*")],
    runner=["java"],
)

add_lang(
    "c", "C", ["c", "h"],
    line_comment="//", block_comment=("/*", "*/"),
    strings=[('"', '"', False), ("'", "'", False)],
    keywords=_w("""auto break case const continue default do else enum extern for goto if inline
        register restrict return sizeof static struct switch typedef union volatile while _Bool
        _Complex _Atomic __attribute__"""),
    builtins=_w("""printf scanf puts gets malloc calloc realloc free memcpy memset strlen strcpy
        strcmp strcat fopen fclose fread fwrite fprintf sprintf snprintf getchar putchar exit
        atoi atof qsort sizeof"""),
    types=_w("void char short int long float double signed unsigned size_t ssize_t bool FILE va_list uint8_t int8_t uint16_t int16_t uint32_t int32_t uint64_t int64_t"),
    constants=_w("NULL true false EOF EXIT_SUCCESS EXIT_FAILURE"),
    extra=[("preproc", r"^\s*#\s*\w+"), ("function", r"\b[A-Za-z_]\w*(?=\s*\()")],
    runner=["cc"],
)

add_lang(
    "cpp", "C++", ["cpp", "cxx", "cc", "hpp", "hxx", "hh", "ino"],
    line_comment="//", block_comment=("/*", "*/"),
    strings=[('"', '"', False), ("'", "'", False)],
    keywords=_w("""alignas alignof and asm auto bitand bitor bool break case catch char char8_t
        char16_t char32_t class compl concept const consteval constexpr constinit const_cast
        continue co_await co_return co_yield decltype default delete do double dynamic_cast else
        enum explicit export extern false float for friend goto if inline int long mutable
        namespace new noexcept not nullptr operator or private protected public register
        reinterpret_cast requires return short signed sizeof static static_assert static_cast
        struct switch template this thread_local throw true try typedef typeid typename union
        unsigned using virtual void volatile wchar_t while override final"""),
    builtins=_w("""std cout cin cerr endl printf malloc free memcpy strlen vector string map set
        unordered_map unordered_set iostream fstream sstream algorithm cstdio cstdlib thread mutex
        make_unique make_shared move forward"""),
    types=_w("int8_t int16_t int32_t int64_t uint8_t uint16_t uint32_t uint64_t size_t string vector map set pair auto"),
    constants=_w("nullptr NULL true false"),
    extra=[("preproc", r"^\s*#\s*\w+"), ("type", r"\b[A-Z][A-Za-z0-9_]*\b"),
           ("function", r"\b[A-Za-z_]\w*(?=\s*\()")],
    runner=["g++"],
)

add_lang(
    "csharp", "C#", ["cs", "csx"],
    line_comment="//", block_comment=("/*", "*/"),
    keywords=_w("""abstract as async await base break case catch checked class const continue
        default delegate do else enum event explicit extern finally fixed for foreach get goto
        if implicit in init interface internal is lock namespace new operator out override params
        partial private protected public readonly record ref return sealed set sizeof stackalloc
        static struct switch this throw try typeof unchecked unsafe using var virtual void
        volatile when where while yield"""),
    builtins=_w("Console WriteLine ReadLine Math String Convert List Dictionary IEnumerable "
                "Task Exception Array Regex DateTime Enumerable"),
    types=_w("bool byte char decimal double float int long object sbyte short string uint ulong ushort"),
    constants=_w("true false null"),
    extra=[("type", r"\b[A-Z][A-Za-z0-9_]*\b"), ("function", r"\b[A-Za-z_]\w*(?=\s*\()")],
    runner=["dotnet"],
)

add_lang(
    "go", "Go", ["go"],
    line_comment="//", block_comment=("/*", "*/"),
    strings=[('"', '"', False), ("`", "`", True), ("'", "'", False)],
    keywords=_w("""break case chan const continue default defer else fallthrough for func go goto
        if import interface map package range return select struct switch type var"""),
    builtins=_w("""append cap close complex copy delete imag len make new panic print println real
        recover fmt println Printf Sprintf Println Errorf errors New Exit"""),
    types=_w("bool byte complex64 complex128 error float32 float64 int int8 int16 int32 int64 rune string uint uint8 uint16 uint32 uint64 uintptr"),
    constants=_w("true false nil iota"),
    extra=[("function", r"(?<=\bfunc\s)\w+"), ("function", r"\b[A-Za-z_]\w*(?=\s*\()")],
    runner=["go", "run"],
)

add_lang(
    "rust", "Rust", ["rs"],
    line_comment="//", block_comment=("/*", "*/"),
    strings=[('"', '"', False), ("'", "'", False)],
    keywords=_w("""as async await break const continue crate dyn else enum extern false fn for if
        impl in let loop match mod move mut pub ref return self Self static struct super trait
        true type union unsafe use where while"""),
    builtins=_w("""println print eprintln format vec panic assert assert_eq todo unimplemented
        Some None Ok Err String Vec Box Rc Arc HashMap HashSet Iterator Option Result io fs
        env process str"""),
    types=_w("i8 i16 i32 i64 i128 isize u8 u16 u32 u64 u128 usize f32 f64 bool char str"),
    constants=_w("true false None Some Ok Err"),
    extra=[("function", r"(?<=\bfn\s)\w+"), ("type", r"\b[A-Z][A-Za-z0-9_]*\b"),
           ("preproc", r"#!?\[[^\]]*\]")],
    runner=["rustc"],
)

add_lang(
    "ruby", "Ruby", ["rb", "rake", "gemspec", "ru"],
    line_comment="#",
    keywords=_w("""alias and begin break case class def defined? do else elsif end ensure for if in
        module next nil not or redo rescue retry return self super then undef unless until when
        while yield require require_relative attr_accessor attr_reader"""),
    builtins=_w("puts print p gets each map select reject inject reduce length size push pop "
                "to_s to_i to_a new initialize"),
    constants=_w("true false nil __FILE__ __LINE__"),
    extra=[("function", r"(?<=\bdef\s)\w+"), ("type", r"\b[A-Z][A-Za-z0-9_]*\b"),
           ("preproc", r"@\w+")],
    runner=["ruby"],
)

add_lang(
    "perl", "Perl", ["pl", "pm", "t"],
    line_comment="#",
    keywords=_w("""my our local sub use no package require if elsif else unless while until for
        foreach do last next redo return print say die warn and or not eq ne lt gt le ge cmp"""),
    builtins=_w("""chomp chop push pop shift unshift split join keys values each sort reverse "
        length substr index sprintf printf open close print warn die defined undef ref scalar"""),
    constants=_w("true false undef __FILE__ __LINE__"),
    extra=[("preproc", r"[$@%&][A-Za-z_]\w*"), ("function", r"\b[A-Za-z_]\w*(?=\s*\()")],
    runner=["perl"],
)

add_lang(
    "php", "PHP", ["php", "phtml"],
    line_comment="//", block_comment=("/*", "*/"),
    keywords=_w("""abstract and array as break callable case catch class clone const continue
        declare default do echo else elseif empty enddeclare endfor endforeach endif endswitch
        endwhile enum extends final finally fn for foreach function global goto if implements
        include include_once instanceof insteadof interface isset list match namespace new or
        print private protected public readonly require require_once return static switch throw
        trait try unset use var while xor yield"""),
    builtins=_w("""echo print_r var_dump strlen count array_map array_filter implode explode "
        sprintf json_encode json_decode file_get_contents fwrite curl_init PDO mysqli"""),
    types=_w("int float string bool array object void mixed callable iterable self static parent null"),
    constants=_w("true false null TRUE FALSE NULL PHP_EOL"),
    extra=[("preproc", r"\$\w+"), ("function", r"\b[A-Za-z_]\w*(?=\s*\()")],
    runner=["php"],
)

add_lang(
    "shell", "Shell / Bash", ["sh", "bash", "zsh", "ksh", "fish", "profile", "bashrc"],
    line_comment="#",
    strings=[('"', '"', True), ("'", "'", True), ("`", "`", False)],
    keywords=_w("""if then elif else fi for while until do done case esac function in select
        return break continue local export readonly declare typeset unset shift source alias
        time coproc"""),
    builtins=_w("""echo printf read cd pwd ls cp mv rm mkdir rmdir touch cat grep sed awk find
        xargs cut sort uniq head tail wc chmod chown ps kill sleep test exit set trap eval exec
        command type hash getopts"""),
    constants=_w("true false"),
    extra=[("preproc", r"\$\{?\w+\}?|\$[0-9@*#?$!-]"), ("function", r"\b[A-Za-z_]\w*(?=\s*\()")],
    runner=["bash"],
)

add_lang(
    "sql", "SQL", ["sql", "psql", "mysql"], ignore_case=True,
    line_comment="--", block_comment=("/*", "*/"),
    keywords=_w("""select from where insert into values update set delete create table alter drop
        primary key foreign references not null unique index view join left right inner outer full
        cross on group by order having limit offset as and or in is like between distinct union all
        exists case when then else end begin commit rollback grant revoke"""),
    builtins=_w("""count sum avg min max coalesce cast substring upper lower trim now date
        varchar int integer text boolean timestamp serial"""),
    constants=_w("true false null NULL"),
    extra=[("type", r"\b(?:varchar|int|integer|text|boolean|timestamp|serial)\b")],
)

add_lang(
    "pascal", "Pascal", ["pas", "pp", "dpr", "lpr"], ignore_case=True,
    line_comment="//", block_comment=("{", "}"),
    strings=[("'", "'", False), ('"', '"', False)],
    keywords=_w("""program unit interface implementation uses begin end var const type procedure
        function if then else while do repeat until for to downto case of record array set file
        with in class object constructor destructor property try except finally raise private
        public protected published override virtual abstract inline label goto"""),
    builtins=_w("""writeln write readln read length setlength inc dec ord chr round trunc int
        format floattoStr strtoint showmessage assign reset rewrite close new dispose"""),
    types=_w("integer real boolean char string byte word longint single double extended pointer TObject"),
    constants=_w("true false nil maxint"),
    extra=[("function", r"(?<=\bfunction\s)\w+"), ("function", r"(?<=\bprocedure\s)\w+"),
           ("type", r"\b[A-Z][A-Za-z0-9_]*\b")],
    runner=["fpc"],
)

add_lang(
    "lua", "Lua", ["lua"],
    line_comment="--", block_comment=("--[[", "]]"),
    keywords=_w("""and break do else elseif end for function goto if in local nil not or repeat
        return then until while"""),
    builtins=_w("""print pairs ipairs type tostring tonumber require pcall error assert setmetatable
        getmetatable table string math io os coroutine select next rawget rawset"""),
    constants=_w("true false nil"),
    extra=[("function", r"(?<=\bfunction\s)[\w.:]+"), ("function", r"\b[A-Za-z_]\w*(?=\s*\()")],
    runner=["lua"],
)

add_lang(
    "markdown", "Markdown", ["md", "markdown", "mdown", "mkd"],
    kind="markdown",
)

add_lang(
    "yaml", "YAML", ["yaml", "yml"],
    kind="config", line_comment="#",
    strings=[('"', '"', False), ("'", "'", False)],
    constants=_w("true false null yes no on off ~"),
)

add_lang(
    "toml", "TOML / INI", ["toml", "ini", "cfg", "conf", "properties", "gitconfig", "desktop"],
    kind="config", line_comment="#",
    strings=[('"', '"', False), ("'", "'", False)],
    constants=_w("true false"),
)

add_lang(
    "makefile", "Makefile", ["mk", "makefile", "mak"],
    kind="config", line_comment="#",
    strings=[('"', '"', False), ("'", "'", False)],
    keywords=_w("ifeq ifneq ifdef ifndef else endif include export define endef "
                "PHONY all clean install uninstall"),
    extra=[("function", r"^\t.*$"), ("preproc", r"\$[({][^)}]*[)}]")],
)

add_lang(
    "text", "Plain Text", ["txt", "log", "csv", "text"], kind="text",
)
add_lang(
    "diff", "Diff / Patch", ["diff", "patch"], kind="text",
)


def language_for_path(path):
    if not path:
        return LANGUAGES["text"]
    base = os.path.basename(path).lower()
    if base in ("makefile", "gnumakefile"):
        return LANGUAGES["makefile"]
    if base in ("dockerfile", ".bashrc", ".profile", ".zshrc"):
        return LANGUAGES["shell"]
    if base in (".gitignore", ".gitattributes", ".env"):
        return LANGUAGES["text"]
    ext = base.rsplit(".", 1)[-1] if "." in base else ""
    for lang in LANGUAGES.values():
        if ext in lang["exts"]:
            return lang
    return LANGUAGES["text"]


LANG_BY_NAME = {}
for _l in LANGUAGES.values():
    LANG_BY_NAME[_l["name"].lower()] = _l
    LANG_BY_NAME[_l["key"]] = _l


# ---------------------------------------------------------------------------
#  Syntax scanner builder
# ---------------------------------------------------------------------------
_SCANNER_CACHE = {}


def _esc(s):
    return re.escape(s)


def _string_pattern(open_delim, close_delim, multiline):
    o, c = _esc(open_delim), _esc(close_delim)
    if multiline:
        return "%s(?:\\\\.|(?!%s)[\\s\\S])*?(?:%s|$)" % (o, c, c)
    if open_delim == close_delim:
        return '%s(?:\\\\.|(?!%s)[^\\\\\\n])*%s' % (o, o, c)
    return '%s(?:\\\\.|[^\\\\\\n])*?%s' % (o, c)


def _build_scanner(lang):
    key = lang["key"]
    if key in _SCANNER_CACHE:
        return _SCANNER_CACHE[key]
    rules = []
    kind = lang["kind"]

    if kind == "markup":
        rules = [
            ("comment", r"<!--[\s\S]*?(?:-->|$)"),
            ("preproc", r"<!DOCTYPE[^>]*>"),
            ("string", r'"[^"\n]*"|' + r"'[^'\n]*'"),
            ("tag", r"</?[A-Za-z][\w:.-]*"),
            ("tag", r"/>|>"),
            ("attr", r"\b[A-Za-z_:][-\w:.]*(?=\s*=)"),
            ("entity", r"&[#\w]+;"),
        ]
    elif kind == "css":
        rules = [
            ("comment", r"/\*[\s\S]*?(?:\*/|$)"),
            ("string", r'"[^"\n]*"|' + r"'[^'\n]*'"),
            ("constant", r"#[0-9a-fA-F]{3,8}\b"),
            ("keyword", r"@[-\w]+|!important"),
            ("attr", r"[.#][-\w]+"),
            ("builtin", r"[-A-Za-z]+(?=\s*:)"),
            ("number", r"-?\d+(?:\.\d+)?(?:px|em|rem|%|vh|vw|vmin|vmax|s|ms|fr|deg|ch|ex|pt)?\b"),
            ("tag", r"&?[A-Za-z][-\w]*(?=[\s,{:.\[]|$)"),
        ]
    elif kind == "markdown":
        rules = [
            ("comment", r"^```[\s\S]*?(?:^```|$)"),
            ("comment", r"^~~~[\s\S]*?(?:^~~~|$)"),
            ("heading", r"^#{1,6}[^\n]*$"),
            ("preproc", r"^\s*>.*$"),
            ("number", r"^\s*\d+[.)]\s"),
            ("tag", r"^\s*[-*+]\s"),
            ("keyword", r"\*\*[^*\n]+\*\*|__[^_\n]+__"),
            ("builtin", r"\*[^*\n]+\*|(?<![\w_])_[^_\n]+_(?![\w_])"),
            ("string", r"`[^`\n]+`"),
            ("string", r"!?\[[^\]\n]*\]\([^)\n]*\)"),
            ("entity", r"^\s*\|.*\|\s*$"),
            ("type", r"<[^>\n]+>"),
        ]
    else:  # code / config / text
        bc = lang.get("block_comment")
        if bc:
            rules.append(("comment", _esc(bc[0]) + r"[\s\S]*?(?:" + _esc(bc[1]) + r"|$)"))
        lc = lang.get("line_comment")
        if lc:
            rules.append(("comment", _esc(lc) + r"[^\n]*"))
        if kind == "config" and key in ("yaml", "toml"):
            rules.append(("attr", r"^\s*[-\w.\"']+(?=\s*[:=])"))
            rules.append(("tag", r"^\s*\[[^\]\n]+\]"))
        if kind == "config" and key == "makefile":
            rules.append(("function", r"^\t[^\n]*"))
            rules.append(("attr", r"^[A-Za-z_][\w.]*(?=\s*[+:?]?=)"))
        if lang["strings"]:
            for s in lang["strings"]:
                rules.append(("string", _string_pattern(s[0], s[1], s[2])))
        if key == "json":
            rules.append(("attr", r'"[^"\n]*"(?=\s*:)'))
        for name, pat in lang.get("extra", []):
            if name == "preproc":
                rules.append(("preproc", pat))
        if lang["constants"]:
            rules.append(("constant", r"\b(?:" + "|".join(sorted(map(_esc, lang["constants"]), key=len, reverse=True)) + r")\b"))
        if lang["keywords"]:
            rules.append(("keyword", r"\b(?:" + "|".join(sorted(map(_esc, lang["keywords"]), key=len, reverse=True)) + r")\b"))
        if lang["types"]:
            rules.append(("type", r"\b(?:" + "|".join(sorted(map(_esc, lang["types"]), key=len, reverse=True)) + r")\b"))
        if lang["builtins"]:
            rules.append(("builtin", r"\b(?:" + "|".join(sorted(map(_esc, lang["builtins"]), key=len, reverse=True)) + r")\b"))
        rules.append(("number", r"\b(?:0[xX][0-9a-fA-F_]+|0[bB][01_]+|\d[\d_]*(?:\.[\d_]+)?(?:[eE][+-]?\d+)?)[uUlLfFjJ]*\b"))
        for name, pat in lang.get("extra", []):
            if name in ("function", "type") and lang["keywords"]:
                rules.append((name, pat))
        if kind == "code":
            rules.append(("function", r"\b[A-Za-z_]\w*(?=\s*\()"))

    flags = re.MULTILINE | (re.IGNORECASE if lang.get("ignore_case") else 0)
    scanner = re.compile("|".join("(?P<g%d>%s)" % (i, p) for i, (_, p) in enumerate(rules)),
                         flags)
    tagmap = {"g%d" % i: t for i, (t, _) in enumerate(rules)}
    _SCANNER_CACHE[key] = (scanner, tagmap)
    return scanner, tagmap


WORD_RE = re.compile(r"[A-Za-z_][A-Za-z0-9_]*")


# ---------------------------------------------------------------------------
#  Config helpers
# ---------------------------------------------------------------------------
DEFAULT_CONFIG = {
    "theme": "black",
    "font_family": "",
    "font_size": 11,
    "show_line_numbers": True,
    "wrap": False,
    "autocomplete": True,
    "auto_pairs": True,
    "highlight_current_line": True,
    "tab_width": 4,
    "recent": [],
    "geometry": "1150x740",
    "show_output": False,
}


def load_config():
    cfg = dict(DEFAULT_CONFIG)
    if not os.path.exists(CONFIG_FILE) and os.path.isdir(_LEGACY_CONFIG_DIR):
        try:
            os.makedirs(CONFIG_DIR, exist_ok=True)
            for name in os.listdir(_LEGACY_CONFIG_DIR):
                shutil.copy2(os.path.join(_LEGACY_CONFIG_DIR, name),
                             os.path.join(CONFIG_DIR, name))
        except Exception:
            pass
    try:
        with open(CONFIG_FILE, "r", encoding="utf-8") as fh:
            data = json.load(fh)
        if isinstance(data, dict):
            cfg.update({k: v for k, v in data.items() if k in DEFAULT_CONFIG})
    except Exception:
        pass
    return cfg


def save_config(cfg):
    try:
        os.makedirs(CONFIG_DIR, exist_ok=True)
        with open(CONFIG_FILE, "w", encoding="utf-8") as fh:
            json.dump(cfg, fh, indent=2)
    except Exception:
        pass


# ---------------------------------------------------------------------------
#  Editor pane
# ---------------------------------------------------------------------------
class EditorPane(tk.Frame):
    """A single editable buffer: gutter + text widget."""

    def __init__(self, master, app, path=None):
        super().__init__(master, bd=0, highlightthickness=0)
        self.app = app
        self.path = path
        self.dirty = False
        self.lang = language_for_path(path)
        self._hl_job = None
        self._words = None
        self._words_dirty = True
        self._bracket_index = None
        self._match_index = None

        self.columnconfigure(1, weight=1)
        self.rowconfigure(0, weight=1)

        self.gutter = tk.Canvas(self, width=52, bd=0, highlightthickness=0,
                                takefocus=0)
        self.gutter.grid(row=0, column=0, sticky="ns")

        self.text = tk.Text(
            self, wrap="none", bd=0, highlightthickness=0, padx=8, pady=4,
            undo=True, maxundo=-1, autoseparators=True, insertwidth=2,
            insertbackground="white", tabs=self.app.tab_px, font=self.app.font,
        )
        self.text.grid(row=0, column=1, sticky="nsew")

        self.vsb = ttk.Scrollbar(self, orient="vertical", command=self._on_scroll)
        self.vsb.grid(row=0, column=2, sticky="ns")
        self.hsb = ttk.Scrollbar(self, orient="horizontal", command=self.text.xview)
        self.hsb.grid(row=1, column=1, sticky="ew")
        self.text.configure(yscrollcommand=self._on_yscroll, xscrollcommand=self.hsb.set)

        self._bind_events()
        self.apply_theme()

    # -- theme / font -------------------------------------------------------
    def apply_theme(self):
        t = self.app.theme
        self.configure(bg=t["bg"])
        self.gutter.configure(bg=t["gutter_bg"], highlightthickness=0)
        self.text.configure(bg=t["bg"], fg=t["fg"], insertbackground=t["caret"],
                            selectbackground=t["sel"], selectforeground=t["fg"],
                            font=self.app.font, tabs=self.app.tab_px,
                            inactiveselectbackground=t["sel"])
        for name, (color, style) in t["syntax"].items():
            font = self.app.font
            if style == "bold":
                font = self.app.font_bold
            elif style == "italic":
                font = self.app.font_italic
            self.text.tag_configure(name, foreground=color, font=font)
        self.text.tag_configure("currentline", background=t["cur_line"])
        self.text.tag_configure("sel_match", background=t["sel"])
        self.text.tag_configure("find_all", background=t["sel"])
        self.text.tag_configure("find_cur", background=t["accent"], foreground=t["bg"])
        self.text.tag_configure("bracket", background=t["sel"], underline=True)
        self.text.tag_raise("currentline", "sel")
        self.text.tag_lower("currentline")
        self.redraw_gutter()
        self.highlight_visible()

    def set_wrap(self, on):
        self.text.configure(wrap="word" if on else "none")
        if on:
            self.hsb.grid_remove()
        else:
            self.hsb.grid()

    # -- scroll / gutter ----------------------------------------------------
    def _on_scroll(self, *args):
        self.text.yview(*args)
        self.redraw_gutter()

    def _on_yscroll(self, first, last):
        self.vsb.set(first, last)
        self.redraw_gutter()
        if self.app.cfg["highlight_current_line"]:
            pass
        total = int(self.text.index("end-1c").split(".")[0])
        if total > MAX_HIGHLIGHT_LINES:
            self.schedule_highlight(40)

    def redraw_gutter(self):
        if not self.app.cfg["show_line_numbers"]:
            if self.gutter.winfo_ismapped():
                self.gutter.grid_remove()
            return
        if not self.gutter.winfo_ismapped():
            self.gutter.grid()
        g = self.gutter
        g.delete("all")
        t = self.app.theme
        txt = self.text
        try:
            height = txt.winfo_height()
            first = max(1, int(txt.index("@0,0").split(".")[0]) - 1)
            last = int(txt.index("@0,%d" % max(height, 1)).split(".")[0]) + 1
        except Exception:
            return
        cur = int(txt.index("insert").split(".")[0])
        digits = len(str(max(last, 1)))
        width = max(44, 16 + digits * 8)
        if int(g["width"]) != width:
            g.configure(width=width)
        # use the text widget's real line geometry so numbers never drift
        for ln in range(first, last + 1):
            try:
                info = txt.dlineinfo("%d.0" % ln)
            except Exception:
                info = None
            if not info:
                continue
            y, h = info[1], info[3]
            g.create_text(width - 8, y + h / 2, anchor="e", text=str(ln),
                          fill=t["gutter_cur"] if ln == cur else t["gutter_fg"],
                          font=self.app.font_small)
        g.create_line(width - 1, 0, width - 1, max(height, txt.winfo_height()),
                      fill=t["border"])

    # -- highlighting -------------------------------------------------------
    def schedule_highlight(self, delay=70):
        if self._hl_job:
            try:
                self.after_cancel(self._hl_job)
            except Exception:
                pass
        self._hl_job = self.after(delay, self.highlight_visible)

    def highlight_visible(self):
        self._hl_job = None
        self._words_dirty = True
        scanner, tagmap = _build_scanner(self.lang)
        txt = self.text
        total = int(txt.index("end-1c").split(".")[0])
        if total <= MAX_HIGHLIGHT_LINES:
            start, end = "1.0", "end-1c"
        else:
            try:
                height = txt.winfo_height()
                first = max(1, int(txt.index("@0,0").split(".")[0]) - 60)
                last = int(txt.index("@0,%d" % max(height, 1)).split(".")[0]) + 60
            except Exception:
                first, last = 1, 200
            if self._bracket_index is not None:
                first = min(first, max(1, self._bracket_index[0] - 40))
            start, end = "%d.0" % first, "%d.0" % last
        for tag in TAG_NAMES:
            txt.tag_remove(tag, start, end)
        segment = txt.get(start, end)
        for m in scanner.finditer(segment):
            tag = tagmap.get(m.lastgroup)
            if not tag:
                continue
            txt.tag_add(tag, "%s+%dc" % (start, m.start()), "%s+%dc" % (start, m.end()))

    # -- events -------------------------------------------------------------
    def _bind_events(self):
        t = self.text
        t.bind("<KeyRelease>", self._on_key_release)
        t.bind("<ButtonRelease-1>", self._on_click)
        t.bind("<Button-1>", self._on_click)
        t.bind("<Configure>", lambda e: self.redraw_gutter())
        t.bind("<<Modified>>", self._on_modified)
        t.bind("<Tab>", self._on_tab)
        t.bind("<Shift-Tab>", self._on_shift_tab)
        t.bind("<KeyPress>", self._on_key_press, add="+")
        t.bind("<Up>", lambda e: self._nav_completion(-1))
        t.bind("<Down>", lambda e: self._nav_completion(1))
        t.bind("<Return>", self._on_return)
        t.bind("<BackSpace>", self._on_backspace)
        t.bind("<Control-slash>", lambda e: self.toggle_comment())
        t.bind("<Control-space>", self._manual_complete)
        t.bind("<Control-d>", self._duplicate_line)
        t.bind("<Control-Shift-K>", self._delete_line)
        t.bind("<Alt-Up>", lambda e: self._move_line(-1))
        t.bind("<Alt-Down>", lambda e: self._move_line(1))
        t.bind("<Control-a>", self._select_all)
        t.bind("<Escape>", lambda e: self.app.hide_completion())
        t.bind("<Control-Button-4>", lambda e: self.app.change_font(1))
        t.bind("<Control-Button-5>", lambda e: self.app.change_font(-1))
        t.bind("<Control-MouseWheel>", lambda e: self.app.change_font(1 if e.delta > 0 else -1))

    def _nav_completion(self, delta):
        if self.app.completion_active:
            self.app.completion_move(delta)
            return "break"
        return None

    def _on_key_press(self, event=None):
        """Insert the closing partner when an opening bracket/quote is typed."""
        if not self.app.cfg["auto_pairs"] or not event or not event.char:
            return None
        ch = event.char
        pairs = {"(": ")", "[": "]", "{": "}", '"': '"', "`": "`", "'": "'"}
        if ch not in pairs:
            return None
        t = self.text
        if t.tag_ranges("sel"):
            try:
                a, b = t.index("sel.first"), t.index("sel.last")
                sel = t.get(a, b)
                t.delete(a, b)
                t.insert(a, ch + sel + pairs[ch])
                t.mark_set("insert", b + "+1c")
                return "break"
            except Exception:
                return None
        idx = t.index("insert")
        nxt = t.get(idx, "%s+1c" % idx)
        prev = t.get("%s-1c" % idx, idx) if idx != "1.0" else ""
        # don't auto-close a quote right after a word character (don't, it's)
        if ch in "\"'`" and (prev.isalnum() or prev in "\"'`"):
            return None
        if nxt and nxt not in " \t\n)]},;:":
            return None
        self.app.hide_completion()
        t.insert("insert", ch + pairs[ch])
        t.mark_set("insert", "insert-1c")
        return "break"

    def _select_all(self, event=None):
        self.text.tag_add("sel", "1.0", "end-1c")
        self.text.mark_set("insert", "1.0")
        return "break"

    def _on_click(self, event=None):
        self.update_current_line()
        self.match_bracket()

    def _on_key_release(self, event=None):
        self.schedule_highlight()
        self.update_current_line()
        self.match_bracket()
        self.redraw_gutter()
        sym = event.keysym if event else ""
        nav = {"Up", "Down", "Left", "Right", "Home", "End", "Prior", "Next",
               "Shift_L", "Shift_R", "Control_L", "Control_R", "Alt_L", "Alt_R",
               "Escape", "F5", "Tab"}
        char = event.char if event else ""
        if char and not (char.isalnum() or char == "_"):
            self.app.hide_completion()
        elif self.app.cfg["autocomplete"] and sym not in nav and len(sym) <= 2:
            self.app.maybe_complete(self, sym)
        elif sym in nav:
            self.app.hide_completion()
        self.app.update_status()

    def _on_modified(self, event=None):
        if not self.text.edit_modified():
            return
        self.text.edit_modified(False)
        if not self.dirty:
            self.dirty = True
            self.app.refresh_tab_title(self)
        self.app.update_status()

    def _on_return(self, event=None):
        if self.app.completion_active:
            self.app.completion_accept()
            return "break"
        self.app.hide_completion()
        t = self.text
        idx = t.index("insert")
        line_start = t.index("insert linestyle") if False else t.index("insert").split(".")[0] + ".0"
        line = t.get(line_start, idx)
        indent = re.match(r"[ \t]*", line).group(0)
        indent = indent.replace("\t", " " * self.app.cfg["tab_width"])
        stripped = line.rstrip()
        extra = ""
        if stripped.endswith(":"):
            extra = " " * self.app.cfg["tab_width"]
        elif stripped.endswith(("{", "[", "(", "=>")) and self.lang["kind"] == "code":
            extra = " " * self.app.cfg["tab_width"]
        t.insert("insert", "\n" + indent + extra)
        t.see("insert")
        self.schedule_highlight()
        self.redraw_gutter()
        return "break"

    def _on_backspace(self, event=None):
        t = self.text
        if t.tag_ranges("sel"):
            return None
        idx = t.index("insert")
        line_start = idx.split(".")[0] + ".0"
        before = t.get(line_start, idx)
        # Backspace inside leading whitespace jumps to the previous tab stop.
        # (Before 2.0.1 a 4-space auto-indent deleted nothing at all, because
        # the old code removed the indent and then pasted it straight back.)
        if before and before.strip() == "":
            width = max(1, int(self.app.cfg["tab_width"]))
            n = len(before)
            remove = min(n, n - ((n - 1) // width) * width)
            if remove <= 0:
                return None
            t.delete("%s+%dc" % (line_start, n - remove), idx)
            return "break"
        # auto-pair removal
        if self.app.cfg["auto_pairs"]:
            pairs = {"(": ")", "[": "]", "{": "}", '"': '"', "'": "'", "`": "`"}
            if idx != "1.0":
                prev = t.get("%s-1c" % idx, idx)
                nxt = t.get(idx, "%s+1c" % idx)
                if prev in pairs and nxt == pairs[prev]:
                    t.delete(idx, "%s+1c" % idx)
                    return "break"
        return None

    def _on_tab(self, event=None):
        t = self.text
        if self.app.completion_active:
            self.app.completion_accept()
            return "break"
        if t.tag_ranges("sel"):
            self.indent_selection(1)
            return "break"
        width = self.app.cfg["tab_width"]
        idx = t.index("insert")
        col = int(idx.split(".")[1])
        pad = width - (col % width) if not self.lang["kind"] == "config" else width
        t.insert("insert", " " * max(1, pad))
        return "break"

    def _on_shift_tab(self, event=None):
        self.indent_selection(-1)
        return "break"

    def indent_selection(self, direction):
        t = self.text
        width = self.app.cfg["tab_width"]
        if not t.tag_ranges("sel"):
            if direction < 0:
                idx = t.index("insert")
                line_start = idx.split(".")[0] + ".0"
                cur = t.get(line_start, idx)
                cut = min(len(cur) - len(cur.lstrip(" ")), width)
                if cut:
                    t.delete(line_start, "%s+%dc" % (line_start, cut))
            else:
                t.insert("insert", " " * width)
            return
        first = int(t.index("sel.first").split(".")[0])
        last = int(t.index("sel.last").split(".")[0])
        if t.index("sel.last").split(".")[1] == "0" and last > first:
            last -= 1
        t.edit_separator()
        for ln in range(first, last + 1):
            start = "%d.0" % ln
            if direction > 0:
                t.insert(start, " " * width)
            else:
                cur = t.get(start, "%d.4" % ln)
                cut = min(len(cur) - len(cur.lstrip(" ")), width)
                if cut:
                    t.delete(start, "%d.%d" % (ln, cut))
        t.edit_separator()
        t.tag_add("sel", "%d.0" % first, "%d.end" % last)

    def _manual_complete(self, event=None):
        self.app.show_completion(self, force=True)
        return "break"

    def _duplicate_line(self, event=None):
        t = self.text
        line = t.get("insert linestart", "insert lineend")
        t.insert("insert lineend", "\n" + line)
        t.mark_set("insert", "insert lineend+1line")
        t.see("insert")
        return "break"

    def _delete_line(self, event=None):
        t = self.text
        if t.tag_ranges("sel"):
            t.delete("sel.first", "sel.last")
            return "break"
        t.delete("insert linestart", "insert lineend +1c")
        return "break"

    def _move_line(self, delta):
        t = self.text
        ln = int(t.index("insert").split(".")[0])
        total = int(t.index("end-1c").split(".")[0])
        target = ln + delta
        if target < 1 or target > total:
            return "break"
        t.edit_separator()
        cur = t.get("%d.0" % ln, "%d.end" % ln)
        other = t.get("%d.0" % target, "%d.end" % target)
        t.delete("%d.0" % min(ln, target), "%d.end" % max(ln, target))
        block = other + "\n" + cur if delta > 0 else cur + "\n" + other
        t.insert("%d.0" % min(ln, target), block)
        t.mark_set("insert", "%d.%d" % (target, int(t.index("insert").split(".")[1])))
        t.edit_separator()
        self.schedule_highlight()
        return "break"

    # -- decoration ---------------------------------------------------------
    def update_current_line(self):
        t = self.text
        t.tag_remove("currentline", "1.0", "end")
        if self.app.cfg["highlight_current_line"]:
            t.tag_add("currentline", "insert linestart", "insert lineend+1c")

    def match_bracket(self):
        t = self.text
        t.tag_remove("bracket", "1.0", "end")
        pairs = {"(": ")", "[": "]", "{": "}", ")": "(", "]": "[", "}": "{"}
        idx = t.index("insert")
        candidates = []
        if idx != "1.0":
            candidates.append(("%s-1c" % idx, idx))
        candidates.append((idx, "%s+1c" % idx))
        for a, b in candidates:
            ch = t.get(a, b)
            if ch in pairs:
                pos = self._find_matching(a, ch, pairs[ch])
                if pos:
                    t.tag_add("bracket", a, b)
                    t.tag_add("bracket", pos, "%s+1c" % pos)
                    return

    BRACKET_RE = re.compile(r"[(){}\[\]]")

    def _find_matching(self, start, ch, other):
        """Return the index of the bracket matching the one at `start`."""
        t = self.text
        line = int(t.index(start).split(".")[0])
        lo = max(1, line - 400)
        hi = line + 400
        base = "%d.0" % lo
        window = t.get(base, "%d.0" % hi)
        before = t.get(base, start)
        offset = len(before)
        if ch not in "([{":
            offset += 1        # include the closing bracket we are sitting on
        matches = list(self.BRACKET_RE.finditer(window))
        forward = ch in "([{"
        depth = 0
        if forward:
            seq = [m for m in matches if m.start() >= offset]
        else:
            seq = [m for m in reversed(matches) if m.start() < offset]
        for m in seq:
            c = m.group()
            if c == ch:
                depth += 1
            elif c == other:
                depth -= 1
                if depth == 0:
                    seg = window[:m.start()]
                    nl = seg.count("\n")
                    if nl == 0:
                        return "%d.%d" % (lo, m.start())
                    return "%d.%d" % (lo + nl, m.start() - seg.rfind("\n") - 1)
        return None

    # -- editing utilities --------------------------------------------------
    def toggle_comment(self):
        lc = self.lang.get("line_comment")
        if not lc:
            return
        t = self.text
        t.edit_separator()
        if t.tag_ranges("sel"):
            first = int(t.index("sel.first").split(".")[0])
            last = int(t.index("sel.last").split(".")[0])
        else:
            first = last = int(t.index("insert").split(".")[0])
        todo = [ln for ln in range(first, last + 1)
                if t.get("%d.0" % ln, "%d.end" % ln).strip()]
        if not todo:
            return
        uncomment = all(t.get("%d.0" % ln, "%d.end" % ln).lstrip().startswith(lc) for ln in todo)
        for ln in todo:
            line = t.get("%d.0" % ln, "%d.end" % ln)
            indent = len(line) - len(line.lstrip())
            if uncomment:
                t.delete("%d.%d" % (ln, indent), "%d.%d" % (ln, indent + len(lc)))
                if t.get("%d.%d" % (ln, indent), "%d.%d" % (ln, indent + 1)) == " ":
                    t.delete("%d.%d" % (ln, indent), "%d.%d" % (ln, indent + 1))
            elif line.strip():
                t.insert("%d.%d" % (ln, indent), lc + " ")
        t.edit_separator()
        self.schedule_highlight()

    def word_at(self):
        """Return (word, start_index, end_index) around the insertion cursor."""
        t = self.text
        i = t.index("insert")
        while i != "1.0":
            prev = t.get("%s-1c" % i, i)
            if prev and (prev.isalnum() or prev == "_"):
                i = "%s-1c" % i
            else:
                break
        j = t.index("insert")
        while True:
            nxt = t.get(j, "%s+1c" % j)
            if nxt and (nxt.isalnum() or nxt == "_"):
                j = "%s+1c" % j
            else:
                break
        return t.get(i, j), i, j

    def completion_prefix(self):
        """Return (prefix, word_start, word_end) for the word the cursor sits in.

        ``prefix`` is only the text left of the cursor, while ``word_end`` covers
        the rest of the word so accepting a suggestion replaces the whole word.
        """
        t = self.text
        i = t.index("insert")
        while i != "1.0":
            prev = t.get("%s-1c" % i, i)
            if prev and (prev.isalnum() or prev == "_"):
                i = "%s-1c" % i
            else:
                break
        prefix = t.get(i, "insert")
        j = t.index("insert")
        while True:
            nxt = t.get(j, "%s+1c" % j)
            if nxt and (nxt.isalnum() or nxt == "_"):
                j = "%s+1c" % j
            else:
                break
        return prefix, i, j

    def words(self):
        if self._words is None or self._words_dirty:
            text = self.text.get("1.0", "end-1c")
            found = set(WORD_RE.findall(text[:400000]))
            self._words = found
            self._words_dirty = False
        return self._words

    # -- file io ------------------------------------------------------------
    def set_path(self, path):
        self.path = path
        self.lang = language_for_path(path)
        self.apply_theme()
        self.highlight_visible()

    def load_file(self, path):
        try:
            with open(path, "r", encoding="utf-8", errors="replace") as fh:
                data = fh.read()
        except OSError as exc:
            if exc.errno in (errno.EACCES, errno.EPERM, errno.EROFS):
                self.app.explain_permissions(path, saving=False, readonly=exc.errno == errno.EROFS)
            else:
                messagebox.showerror(APP_NAME, "Could not open file:\n%s\n\n%s" % (path, exc))
            return False
        except Exception as exc:
            messagebox.showerror(APP_NAME, "Could not open file:\n%s\n\n%s" % (path, exc))
            return False
        self.text.delete("1.0", "end")
        self.text.insert("1.0", data)
        self.text.edit_reset()
        self.text.edit_modified(False)
        self.dirty = False
        self.set_path(path)
        self.text.mark_set("insert", "1.0")
        self.text.see("1.0")
        self.highlight_visible()
        self.update_current_line()
        self.redraw_gutter()
        return True

    def save_to(self, path):
        data = self.text.get("1.0", "end-1c")
        if not data.endswith("\n"):
            data += "\n"
        try:
            with open(path, "w", encoding="utf-8", newline="") as fh:
                fh.write(data)
        except OSError as exc:
            if exc.errno in (errno.EACCES, errno.EPERM, errno.EROFS):
                self.app.explain_permissions(path, saving=True, readonly=exc.errno == errno.EROFS)
            else:
                messagebox.showerror(APP_NAME, "Could not save file:\n%s\n\n%s" % (path, exc))
            return False
        except Exception as exc:
            messagebox.showerror(APP_NAME, "Could not save file:\n%s\n\n%s" % (path, exc))
            return False
        self.set_path(path)
        self.dirty = False
        self.text.edit_modified(False)
        return True


# ---------------------------------------------------------------------------
#  Autocomplete popup
# ---------------------------------------------------------------------------
class CompletionPopup:
    """Borderless floating listbox with completion candidates."""

    def __init__(self, app):
        self.app = app
        self.win = None
        self.listbox = None
        self.frame = None
        self.items = []
        self.prefix = ""
        self.word_start = "insert"

    @property
    def active(self):
        return self.win is not None

    def show(self, items, prefix, word_start):
        t = self.app.theme
        if self.win is None:
            self.win = tk.Toplevel(self.app)
            self.win.wm_overrideredirect(True)
            try:
                self.win.wm_attributes("-topmost", True)
            except Exception:
                pass
            self.frame = tk.Frame(self.win, bg=t["accent"], bd=0)
            self.frame.pack(fill="both", expand=True)
            self.listbox = tk.Listbox(
                self.frame, bd=0, highlightthickness=0, activestyle="none",
                exportselection=False, takefocus=0,
            )
            self.listbox.pack(fill="both", expand=True, padx=1, pady=1)
            self.listbox.bind("<ButtonRelease-1>", self._on_click)
        self.listbox.configure(
            bg=t["panel_bg"], fg=t["fg"], selectbackground=t["accent"],
            selectforeground="#ffffff", font=self.app.font_small,
        )
        self.items = items
        self.prefix = prefix
        self.word_start = word_start
        self.listbox.delete(0, "end")
        for it in items:
            self.listbox.insert("end", "  " + it[0])
        self.listbox.selection_clear(0, "end")
        self.listbox.selection_set(0)
        self.listbox.activate(0)
        pane = self.app.current
        if pane is None:
            return
        try:
            bbox = pane.text.bbox("insert")
        except Exception:
            bbox = None
        if not bbox:
            self.hide()
            return
        x = pane.text.winfo_rootx() + bbox[0]
        y = pane.text.winfo_rooty() + bbox[1] + bbox[3]
        width = max(200, max(len(i[0]) for i in items) * 8 + 24)
        rows = min(len(items), 9)
        height = rows * (self.app.line_height + 2) + 4
        sw = self.app.winfo_screenwidth()
        sh = self.app.winfo_screenheight()
        if x + width > sw:
            x = sw - width - 8
        if y + height > sh:
            y = pane.text.winfo_rooty() + bbox[1] - height
        self.win.geometry("%dx%d+%d+%d" % (width, height, x, y))
        self.win.deiconify()
        self.win.lift()

    def hide(self):
        if self.win is not None:
            self.win.destroy()
            self.win = None
            self.listbox = None
            self.frame = None
        self.items = []

    def move(self, delta):
        if not self.items:
            return
        idx = self.listbox.curselection()
        cur = idx[0] if idx else 0
        cur = (cur + delta) % len(self.items)
        self.listbox.selection_clear(0, "end")
        self.listbox.selection_set(cur)
        self.listbox.activate(cur)
        self.listbox.see(cur)

    def selected(self):
        idx = self.listbox.curselection()
        if not idx or not self.items:
            return None
        return self.items[idx[0]]

    def _on_click(self, event=None):
        self.app.completion_accept()


# ---------------------------------------------------------------------------
#  Find / Replace
# ---------------------------------------------------------------------------
class FindDialog(tk.Toplevel):
    def __init__(self, app, replace=False):
        super().__init__(app)
        self.app = app
        self.title("Replace" if replace else "Find")
        self.transient(app)
        self.resizable(False, False)

        self.pane = app.current
        self.var_find = tk.StringVar()
        self.var_rep = tk.StringVar()
        self.var_case = tk.BooleanVar(value=False)
        self.var_regex = tk.BooleanVar(value=False)
        self.var_word = tk.BooleanVar(value=False)
        self.var_in_sel = tk.BooleanVar(value=False)

        frm = tk.Frame(self, padx=10, pady=10)
        frm.pack(fill="both", expand=True)
        self.frm = frm
        tk.Label(frm, text="Find:").grid(row=0, column=0, sticky="w")
        e1 = tk.Entry(frm, textvariable=self.var_find, width=34)
        e1.grid(row=0, column=1, columnspan=3, sticky="we", padx=6, pady=3)
        e1.focus_set()
        if replace:
            tk.Label(frm, text="Replace:").grid(row=1, column=0, sticky="w")
            e2 = tk.Entry(frm, textvariable=self.var_rep, width=34)
            e2.grid(row=1, column=1, columnspan=3, sticky="we", padx=6, pady=3)
        if self.pane and self.pane.text.tag_ranges("sel"):
            try:
                sel = self.pane.text.get("sel.first", "sel.last")
                if "\n" not in sel and len(sel) < 120:
                    self.var_find.set(sel)
            except Exception:
                pass
        opts = tk.Frame(frm)
        opts.grid(row=2, column=1, columnspan=3, sticky="w", padx=6, pady=(4, 0))
        for text, var in (("Match case", self.var_case), ("Regex", self.var_regex),
                          ("Whole word", self.var_word), ("In selection", self.var_in_sel)):
            tk.Checkbutton(opts, text=text, variable=var, bd=0,
                           highlightthickness=0).pack(side="left", padx=(0, 8))
        btns = tk.Frame(frm)
        btns.grid(row=0, column=4, rowspan=3, sticky="n", padx=(6, 0))
        tk.Button(btns, text="Find Next", width=11, command=self.find_next).pack(pady=2)
        tk.Button(btns, text="Find Prev", width=11, command=lambda: self.find_next(back=True)).pack(pady=2)
        if replace:
            tk.Button(btns, text="Replace", width=11, command=self.replace_one).pack(pady=2)
            tk.Button(btns, text="Replace All", width=11, command=self.replace_all).pack(pady=2)
        tk.Button(btns, text="Close", width=11, command=self.close).pack(pady=2)

        self.bind("<Return>", lambda e: self.find_next())
        self.bind("<Shift-Return>", lambda e: self.find_next(back=True))
        self.bind("<Escape>", lambda e: self.close())
        self.var_find.trace_add("write", lambda *a: self.highlight_all())
        self.apply_theme()
        self._center()

    def _center(self):
        self.update_idletasks()
        w = self.winfo_width()
        x = self.app.winfo_rootx() + (self.app.winfo_width() - w) // 2
        y = self.app.winfo_rooty() + 120
        self.geometry("+%d+%d" % (max(0, x), max(0, y)))

    def apply_theme(self):
        t = self.app.theme
        for w in self._walk(self):
            try:
                if isinstance(w, tk.Entry):
                    w.configure(bg=t["bg"], fg=t["fg"], insertbackground=t["caret"],
                                relief="flat", highlightthickness=1,
                                highlightbackground=t["border"], highlightcolor=t["accent"])
                elif isinstance(w, (tk.Label, tk.Checkbutton, tk.Frame)):
                    w.configure(bg=t["panel_bg"], fg=t["fg"])
                    if isinstance(w, tk.Checkbutton):
                        w.configure(activebackground=t["panel_bg"],
                                    activeforeground=t["fg"],
                                    selectcolor=t["bg"], highlightthickness=0)
                elif isinstance(w, tk.Button):
                    w.configure(bg=t["border"], fg=t["fg"], relief="flat", bd=0,
                                activebackground=t["accent"], activeforeground="#fff",
                                padx=6, pady=2)
            except Exception:
                pass
        self.configure(bg=t["panel_bg"])

    def _walk(self, widget):
        for child in widget.winfo_children():
            yield child
            for sub in self._walk(child):
                yield sub

    def close(self):
        if self.master:
            try:
                self.app.clear_search_marks()
            except Exception:
                pass
        self.destroy()

    # -- searching ----------------------------------------------------------
    def _pattern(self):
        text = self.var_find.get()
        if not text:
            return None
        pat = re.escape(text) if not self.var_regex.get() else text
        if self.var_word.get():
            pat = r"\b(?:%s)\b" % pat
        flags = 0 if self.var_case.get() else re.IGNORECASE
        try:
            return re.compile(pat, flags)
        except re.error as exc:
            self.app.set_message("Bad regex: %s" % exc)
            return None

    def _region(self, pane):
        if self.var_in_sel.get() and pane.text.tag_ranges("sel"):
            return pane.text.index("sel.first"), pane.text.index("sel.last")
        return "1.0", "end-1c"

    def highlight_all(self):
        pane = self.pane or self.app.current
        if pane is None:
            return
        pane.text.tag_remove("find_all", "1.0", "end")
        pane.text.tag_remove("find_cur", "1.0", "end")
        rx = self._pattern()
        if rx is None:
            return
        start, end = self._region(pane)
        content = pane.text.get(start, end)
        count = 0
        for m in rx.finditer(content):
            if m.end() == m.start():
                continue
            a = "%s+%dc" % (start, m.start())
            b = "%s+%dc" % (start, m.end())
            pane.text.tag_add("find_all", a, b)
            count += 1
            if count > 4000:
                break
        self.app.set_message("%d match%s" % (count, "" if count == 1 else "es"))

    def find_next(self, back=False):
        pane = self.app.current
        if pane is None:
            return
        self.pane = pane
        rx = self._pattern()
        if rx is None:
            return
        self.highlight_all()
        t = pane.text
        start, end = self._region(pane)
        content = t.get(start, end)
        matches = [m for m in rx.finditer(content) if m.end() > m.start()]
        if not matches:
            self.app.set_message("Not found: %s" % self.var_find.get())
            return
        cur = t.index("insert")
        target = None
        if back:
            for m in reversed(matches):
                if t.compare("%s+%dc" % (start, m.start()), "<", cur):
                    target = m
                    break
            if target is None:
                target = matches[-1]
        else:
            for m in matches:
                if t.compare("%s+%dc" % (start, m.end()), ">", cur):
                    target = m
                    break
            if target is None:
                target = matches[0]
        a = "%s+%dc" % (start, target.start())
        b = "%s+%dc" % (start, target.end())
        t.tag_remove("find_cur", "1.0", "end")
        t.tag_add("find_cur", a, b)
        t.mark_set("insert", b)
        t.see(a)
        self.app.refresh_cursor(pane)
        self.app.set_message("%d of %d" % (matches.index(target) + 1, len(matches)))

    def replace_one(self):
        pane = self.app.current
        if pane is None:
            return
        t = pane.text
        if t.tag_ranges("find_cur"):
            t.delete("find_cur.first", "find_cur.last")
            rep = self.var_rep.get()
            if self.var_regex.get():
                try:
                    rep = re.sub(r"\\(\d)", r"\\\1", rep)
                except Exception:
                    pass
            t.insert("insert", rep)
        self.find_next()

    def replace_all(self):
        pane = self.app.current
        if pane is None:
            return
        rx = self._pattern()
        if rx is None:
            return
        t = pane.text
        start, end = self._region(pane)
        content = t.get(start, end)
        rep = self.var_rep.get()
        if not self.var_regex.get():
            rep = rep.replace("\\", "\\\\")
        new, n = rx.subn(rep, content)
        if n:
            t.edit_separator()
            t.delete(start, end)
            t.insert(start, new)
            t.edit_separator()
        self.app.set_message("Replaced %d occurrence%s" % (n, "" if n == 1 else "s"))


# ---------------------------------------------------------------------------
#  Main application
# ---------------------------------------------------------------------------
class App(tk.Tk):
    def __init__(self, initial_path=None):
        super().__init__()
        self.cfg = load_config()
        self.theme_key = self.cfg.get("theme", "black")
        if self.theme_key not in THEMES:
            self.theme_key = "black"
        self.theme = THEMES[self.theme_key]
        self.completion = CompletionPopup(self)
        self.find_dialog = None
        self._proc = None
        self._queue = []
        self._reader = None
        self.message_job = None

        self.title("%s — %s" % (APP_NAME, APP_VENDOR))
        self.geometry(self.cfg.get("geometry", "1150x740"))
        self.minsize(640, 420)

        self._init_fonts()
        self._build_ui()
        self._build_menu()
        self.apply_theme()
        self._bind_global_keys()

        self.protocol("WM_DELETE_WINDOW", self.on_close)
        self.recent = list(self.cfg.get("recent", []))

        if initial_path and os.path.isfile(initial_path):
            self.open_file(initial_path)
        else:
            self.new_file()

    # -- fonts --------------------------------------------------------------
    def _init_fonts(self):
        from tkinter import font as tkfont
        available = set(tkfont.families(self))
        family = self.cfg.get("font_family") or ""
        if family not in available:
            family = next((f for f in MONO_FONTS if f in available), "TkFixedFont")
        self.font_family = family
        size = int(self.cfg.get("font_size", 11))
        self.font = tkfont.Font(family=family, size=size)
        self.font_bold = tkfont.Font(family=family, size=size, weight="bold")
        self.font_italic = tkfont.Font(family=family, size=size, slant="italic")
        self.font_small = tkfont.Font(family=family, size=max(7, size - 2))
        self.font_ui = tkfont.Font(family="Sans", size=9)
        self.line_height = self.font.metrics("linespace") + 2
        self.tab_px = self.font.measure(" " * int(self.cfg.get("tab_width", 4)))

    def _refresh_metrics(self):
        size = self.font.cget("size")
        self.font.configure(size=size)
        self.font_bold.configure(size=size)
        self.font_italic.configure(size=size)
        self.font_small.configure(size=max(7, size - 2))
        self.line_height = self.font.metrics("linespace") + 2
        self.tab_px = self.font.measure(" " * int(self.cfg.get("tab_width", 4)))

    # -- ui -----------------------------------------------------------------
    def _build_ui(self):
        self.rowconfigure(1, weight=1)
        self.columnconfigure(0, weight=1)

        self.toolbar = tk.Frame(self, bd=0, height=34)
        self.toolbar.grid(row=0, column=0, sticky="ew")
        self.toolbar.grid_propagate(False)
        self.tb_buttons = []

        def add_btn(label, cmd, tip):
            b = tk.Label(self.toolbar, text=label, padx=9, pady=4, bd=0, cursor="hand2")
            b.pack(side="left", padx=(4 if not self.tb_buttons else 0, 0), pady=4)
            b.bind("<Button-1>", lambda e, c=cmd: c())
            b.bind("<Enter>", lambda e, w=b: w.configure(bg=self.theme["border"]))
            b.bind("<Leave>", lambda e, w=b: w.configure(bg=self.theme["toolbar_bg"]))
            self.tb_buttons.append((b, tip))
            return b

        self.btn_new = add_btn("New", self.new_file, "New file (Ctrl+N)")
        self.btn_open = add_btn("Open", self.open_dialog, "Open file (Ctrl+O)")
        self.btn_save = add_btn("Save", self.save_file, "Save (Ctrl+S)")
        self.btn_sep1 = add_btn("│", lambda: None, "")
        self.btn_undo = add_btn("Undo", lambda: self._text_event("<<Undo>>"), "Undo (Ctrl+Z)")
        self.btn_redo = add_btn("Redo", lambda: self._text_event("<<Redo>>"), "Redo (Ctrl+Y)")
        self.btn_sep2 = add_btn("│", lambda: None, "")
        self.btn_find = add_btn("Find", lambda: self.show_find(False), "Find (Ctrl+F)")
        self.btn_run = add_btn("▶ Run", self.run_current, "Run file (F5)")
        self.btn_stop = add_btn("■ Stop", self.stop_run, "Stop (Shift+F5)")

        self.toolbar_right = tk.Frame(self.toolbar, bd=0)
        self.toolbar_right.pack(side="right", padx=6, pady=4)
        self.theme_btn = tk.Label(self.toolbar_right, text="◐ Light", padx=9, pady=4,
                                  bd=0, cursor="hand2")
        self.theme_btn.pack(side="right")
        self.theme_btn.bind("<Button-1>", lambda e: self.toggle_theme())

        self.notebook = ttk.Notebook(self)
        self.notebook.grid(row=1, column=0, sticky="nsew", padx=0, pady=0)
        self.notebook.bind("<<NotebookTabChanged>>", self._on_tab_changed)
        self.notebook.bind("<Button-3>", self._tab_menu)

        self.output_frame = tk.Frame(self, bd=0, height=170)
        self.output_header = tk.Frame(self.output_frame, bd=0)
        self.output_header.pack(fill="x")
        self.output_title = tk.Label(self.output_header, text="  Output", anchor="w")
        self.output_title.pack(side="left", padx=4, pady=3)
        for text, cmd in (("Clear", self.clear_output), ("Stop", self.stop_run),
                          ("Hide", lambda: self.toggle_output(False))):
            lb = tk.Label(self.output_header, text=text, padx=8, cursor="hand2")
            lb.pack(side="right", padx=3, pady=2)
            lb.bind("<Button-1>", lambda e, c=cmd: c())
        self.output = tk.Text(self.output_frame, height=8, bd=0, highlightthickness=0,
                              wrap="word", padx=8, pady=4, state="disabled")
        self.output.pack(fill="both", expand=True)

        # interactive stdin for the running program
        self.input_row = tk.Frame(self.output_frame, bd=0)
        self.input_row.pack(fill="x", side="bottom")
        self.input_prompt = tk.Label(self.input_row, text="›", width=2, anchor="w")
        self.input_prompt.pack(side="left", padx=(8, 0), pady=3)
        self.input_var = tk.StringVar()
        self.input_entry = tk.Entry(self.input_row, textvariable=self.input_var, bd=0,
                                    highlightthickness=1, relief="flat")
        self.input_entry.pack(side="left", fill="x", expand=True, padx=(0, 6), pady=3)
        self.input_hint = tk.Label(self.input_row, text="", anchor="e")
        self.input_hint.pack(side="right", padx=(0, 8), pady=3)
        self.input_entry.bind("<Return>", self.send_input)
        self.input_entry.bind("<KP_Enter>", self.send_input)
        self.input_entry.bind("<Control-c>", lambda e: self.stop_run())
        self._set_input_state(False)
        self.output_frame.grid(row=2, column=0, sticky="nsew")
        self.output_frame.grid_remove()

        self.status = tk.Frame(self, bd=0, height=24)
        self.status.grid(row=3, column=0, sticky="ew")
        self.status.grid_propagate(False)
        self.status_left = tk.Label(self.status, anchor="w", padx=10)
        self.status_left.pack(side="left")
        self.status_right = tk.Label(self.status, anchor="e", padx=10)
        self.status_right.pack(side="right")
        self.status_mid = tk.Label(self.status, anchor="center", padx=10)
        self.status_mid.pack(side="right")

        self.lbl_lang = tk.Label(self.status, anchor="e", padx=10)
        self.lbl_lang.pack(side="right")

    def _build_menu(self):
        menubar = tk.Menu(self)
        self.menubar = menubar

        m_file = tk.Menu(menubar, tearoff=0)
        m_file.add_command(label="New File", accelerator="Ctrl+N", command=self.new_file)
        m_file.add_command(label="Open…", accelerator="Ctrl+O", command=self.open_dialog)
        self.m_recent = tk.Menu(m_file, tearoff=0)
        m_file.add_cascade(label="Open Recent", menu=self.m_recent)
        m_file.add_command(label="Save", accelerator="Ctrl+S", command=self.save_file)
        m_file.add_command(label="Save As…", accelerator="Ctrl+Shift+S", command=self.save_as)
        m_file.add_separator()
        m_file.add_command(label="Close Tab", accelerator="Ctrl+W", command=self.close_tab)
        m_file.add_separator()
        m_file.add_command(label="Exit", accelerator="Ctrl+Q", command=self.on_close)
        menubar.add_cascade(label="File", menu=m_file)
        self.m_file = m_file

        m_edit = tk.Menu(menubar, tearoff=0)
        m_edit.add_command(label="Undo", accelerator="Ctrl+Z", command=lambda: self._text_event("<<Undo>>"))
        m_edit.add_command(label="Redo", accelerator="Ctrl+Y", command=lambda: self._text_event("<<Redo>>"))
        m_edit.add_separator()
        m_edit.add_command(label="Cut", accelerator="Ctrl+X", command=lambda: self._text_event("<<Cut>>"))
        m_edit.add_command(label="Copy", accelerator="Ctrl+C", command=lambda: self._text_event("<<Copy>>"))
        m_edit.add_command(label="Paste", accelerator="Ctrl+V", command=lambda: self._text_event("<<Paste>>"))
        m_edit.add_command(label="Select All", accelerator="Ctrl+A", command=lambda: self.on_pane("_select_all"))
        m_edit.add_separator()
        m_edit.add_command(label="Duplicate Line", accelerator="Ctrl+D", command=lambda: self.on_pane("_duplicate_line"))
        m_edit.add_command(label="Delete Line", accelerator="Ctrl+Shift+K", command=lambda: self.on_pane("_delete_line"))
        m_edit.add_command(label="Toggle Comment", accelerator="Ctrl+/", command=lambda: self.on_pane("toggle_comment"))
        m_edit.add_command(label="Indent", accelerator="Tab", command=lambda: self.on_pane("indent_selection", 1))
        m_edit.add_command(label="Outdent", accelerator="Shift+Tab", command=lambda: self.on_pane("indent_selection", -1))
        m_edit.add_separator()
        m_edit.add_command(label="Autocomplete", accelerator="Ctrl+Space",
                           command=lambda: self.show_completion(self.current, force=True))
        menubar.add_cascade(label="Edit", menu=m_edit)
        self.m_edit = m_edit

        m_search = tk.Menu(menubar, tearoff=0)
        m_search.add_command(label="Find…", accelerator="Ctrl+F", command=lambda: self.show_find(False))
        m_search.add_command(label="Replace…", accelerator="Ctrl+H", command=lambda: self.show_find(True))
        m_search.add_command(label="Find Next", accelerator="F3", command=self.find_next)
        m_search.add_command(label="Find Previous", accelerator="Shift+F3", command=self.find_prev)
        m_search.add_separator()
        m_search.add_command(label="Go to Line…", accelerator="Ctrl+G", command=self.goto_line)
        menubar.add_cascade(label="Search", menu=m_search)
        self.m_search = m_search

        m_view = tk.Menu(menubar, tearoff=0)
        self.var_theme = tk.StringVar(value=self.theme_key)
        m_view.add_radiobutton(label="Black theme", value="black", variable=self.var_theme,
                               accelerator="Ctrl+T", command=lambda: self.set_theme("black"))
        m_view.add_radiobutton(label="Light theme", value="light", variable=self.var_theme,
                               command=lambda: self.set_theme("light"))
        m_view.add_separator()
        m_view.add_command(label="Zoom In", accelerator="Ctrl++", command=lambda: self.change_font(1))
        m_view.add_command(label="Zoom Out", accelerator="Ctrl+-", command=lambda: self.change_font(-1))
        m_view.add_command(label="Reset Zoom", accelerator="Ctrl+0", command=lambda: self.change_font(0))
        m_view.add_separator()
        self.var_lines = tk.BooleanVar(value=self.cfg["show_line_numbers"])
        m_view.add_checkbutton(label="Line Numbers", variable=self.var_lines,
                               command=self.toggle_line_numbers)
        self.var_wrap = tk.BooleanVar(value=self.cfg["wrap"])
        m_view.add_checkbutton(label="Word Wrap", variable=self.var_wrap,
                               command=self.toggle_wrap)
        self.var_curline = tk.BooleanVar(value=self.cfg["highlight_current_line"])
        m_view.add_checkbutton(label="Highlight Current Line", variable=self.var_curline,
                               command=self.toggle_current_line)
        self.var_autocomplete = tk.BooleanVar(value=self.cfg["autocomplete"])
        m_view.add_checkbutton(label="Autocomplete", variable=self.var_autocomplete,
                               command=self.toggle_autocomplete)
        m_view.add_separator()
        m_view.add_command(label="Toggle Output Panel", accelerator="Ctrl+J",
                           command=lambda: self.toggle_output())
        m_view.add_command(label="Full Screen", accelerator="F11", command=self.toggle_fullscreen)
        menubar.add_cascade(label="View", menu=m_view)
        self.m_view = m_view

        m_lang = tk.Menu(menubar, tearoff=0)
        for key in sorted(LANGUAGES, key=lambda k: LANGUAGES[k]["name"]):
            m_lang.add_command(label=LANGUAGES[key]["name"],
                               command=lambda k=key: self.set_language(k))
        menubar.add_cascade(label="Language", menu=m_lang)
        self.m_lang = m_lang

        m_run = tk.Menu(menubar, tearoff=0)
        m_run.add_command(label="Run File", accelerator="F5", command=self.run_current)
        m_run.add_command(label="Stop", accelerator="Shift+F5", command=self.stop_run)
        m_run.add_command(label="Run in Terminal", command=self.run_in_terminal)
        m_run.add_separator()
        m_run.add_command(label="Clear Output", command=self.clear_output)
        m_run.add_command(label="Toggle Output Panel", accelerator="Ctrl+J",
                          command=lambda: self.toggle_output())
        menubar.add_cascade(label="Run", menu=m_run)
        self.m_run = m_run

        m_help = tk.Menu(menubar, tearoff=0)
        m_help.add_command(label="Keyboard Shortcuts", accelerator="F1", command=self.show_shortcuts)
        m_help.add_command(label="About Porag Codes", command=self.show_about)
        m_help.add_separator()
        m_help.add_command(label="Open settings folder", command=self.open_config_folder)
        menubar.add_cascade(label="Help", menu=m_help)
        self.m_help = m_help

        self.config(menu=menubar)
        self.menus = [m_file, m_edit, m_search, m_view, m_lang, m_run, m_help]

    def _bind_global_keys(self):
        b = self.bind_all
        b("<Control-n>", lambda e: self.new_file())
        b("<Control-o>", lambda e: self.open_dialog())
        b("<Control-s>", lambda e: self.save_file())
        b("<Control-Shift-S>", lambda e: self.save_as())
        b("<Control-w>", lambda e: self.close_tab())
        b("<Control-q>", lambda e: self.on_close())
        b("<Control-f>", lambda e: self.show_find(False))
        b("<Control-h>", lambda e: self.show_find(True))
        b("<Control-g>", lambda e: self.goto_line())
        b("<F3>", lambda e: self.find_next())
        b("<Shift-F3>", lambda e: self.find_prev())
        b("<Control-t>", lambda e: self.toggle_theme())
        b("<Control-plus>", lambda e: self.change_font(1))
        b("<Control-equal>", lambda e: self.change_font(1))
        b("<Control-minus>", lambda e: self.change_font(-1))
        b("<Control-Key-0>", lambda e: self.change_font(0))
        b("<F5>", lambda e: self.run_current())
        b("<Shift-F5>", lambda e: self.stop_run())
        b("<F11>", lambda e: self.toggle_fullscreen())
        b("<F1>", lambda e: self.show_shortcuts())
        b("<Control-j>", lambda e: self.toggle_output())
        b("<Control-Tab>", lambda e: self._cycle_tab(1))
        b("<Control-Shift-Tab>", lambda e: self._cycle_tab(-1))
        b("<Control-y>", lambda e: self._text_event("<<Redo>>"))
        b("<Control-z>", lambda e: self._text_event("<<Undo>>"))

    # -- theme --------------------------------------------------------------
    def apply_theme(self):
        t = self.theme
        self.configure(bg=t["bg"])
        t["toolbar_bg"] = t["panel_bg"]
        self.toolbar.configure(bg=t["panel_bg"])
        for b, _ in self.tb_buttons:
            b.configure(bg=t["panel_bg"], fg=t["panel_fg"])
        self.toolbar_right.configure(bg=t["panel_bg"])
        self.theme_btn.configure(bg=t["panel_bg"], fg=t["panel_fg"],
                                 text="◐ Light" if self.theme_key == "black" else "● Dark")
        self.status.configure(bg=t["panel_bg"])
        for w in (self.status_left, self.status_right, self.status_mid, self.lbl_lang):
            w.configure(bg=t["panel_bg"], fg=t["panel_fg"], font=self.font_ui)
        self.status_left.configure(fg=t["fg"])
        self.output_frame.configure(bg=t["border"])
        self.output_header.configure(bg=t["panel_bg"])
        self.output_title.configure(bg=t["panel_bg"], fg=t["fg"], font=self.font_ui)
        for w in self.output_header.winfo_children():
            if isinstance(w, tk.Label):
                w.configure(bg=t["panel_bg"], fg=t["panel_fg"], font=self.font_ui)
        self.output.configure(bg=t["bg"], fg=t["fg"], font=self.font_small,
                              insertbackground=t["caret"])
        self.input_row.configure(bg=t["panel_bg"])
        self.input_prompt.configure(bg=t["panel_bg"], font=self.font_small)
        self.input_hint.configure(bg=t["panel_bg"], font=self.font_ui)
        self.input_entry.configure(font=self.font_small)
        self._set_input_state(self._proc is not None)
        style = ttk.Style(self)
        try:
            style.theme_use("clam")
        except Exception:
            pass
        style.configure("TNotebook", background=t["panel_bg"], borderwidth=0,
                        bordercolor=t["panel_bg"], lightcolor=t["panel_bg"],
                        darkcolor=t["panel_bg"], tabmargins=(0, 4, 0, 0))
        style.configure("TFrame", background=t["bg"], borderwidth=0)
        style.configure("TNotebook.Client", background=t["bg"], borderwidth=0,
                        bordercolor=t["bg"], lightcolor=t["bg"], darkcolor=t["bg"])
        style.configure("TNotebook.Tab", background=t["panel_bg"], foreground=t["panel_fg"],
                        padding=(14, 5), borderwidth=0, font=self.font_ui)
        style.map("TNotebook.Tab",
                  background=[("selected", t["bg"]), ("active", t["border"])],
                  foreground=[("selected", t["fg"])],
                  expand=[("selected", (0, 0, 0, 0))])
        for orient in ("Vertical", "Horizontal"):
            style.configure(
                "%s.TScrollbar" % orient,
                background=t["border"], troughcolor=t["bg"], bordercolor=t["bg"],
                darkcolor=t["border"], lightcolor=t["border"], arrowcolor=t["gutter_fg"],
                borderwidth=0, gripcount=0, relief="flat", arrowsize=12,
            )
            style.map("%s.TScrollbar" % orient,
                      background=[("active", t["accent"]), ("pressed", t["accent"])],
                      arrowcolor=[("active", t["fg"])])
        for m in [self.menubar] + self.menus:
            try:
                m.configure(bg=t["panel_bg"], fg=t["fg"], activebackground=t["accent"],
                            activeforeground="#ffffff", bd=0, relief="flat",
                            activeborderwidth=0, selectcolor=t["accent"])
            except Exception:
                pass
        for b, _ in self.tb_buttons:
            b.configure(font=self.font_ui)
        for pane in self.panes():
            pane.apply_theme()
        self.update_tab_titles()

    def toggle_theme(self):
        self.set_theme("light" if self.theme_key == "black" else "black")

    def set_theme(self, key):
        if key not in THEMES:
            return
        self.theme_key = key
        self.theme = THEMES[key]
        self.cfg["theme"] = key
        self.var_theme.set(key)
        self.apply_theme()
        self.set_message("%s theme" % THEMES[key]["label"])

    # -- panes --------------------------------------------------------------
    def panes(self):
        return [self.notebook.nametowidget(t) for t in self.notebook.tabs()]

    @property
    def current(self):
        try:
            return self.notebook.nametowidget(self.notebook.select())
        except Exception:
            return None

    def on_pane(self, method, *args):
        pane = self.current
        if pane is not None and hasattr(pane, method):
            getattr(pane, method)(*args)

    def _text_event(self, event):
        pane = self.current
        if pane is not None:
            pane.text.event_generate(event)
            pane.text.focus_set()

    def new_file(self, path=None, lang=None):
        pane = EditorPane(self.notebook, self, path)
        pane.set_wrap(self.cfg["wrap"])
        if lang and lang in LANGUAGES:
            pane.lang = LANGUAGES[lang]
        self.notebook.add(pane, text="untitled")
        self.notebook.select(pane)
        pane.text.focus_set()
        self.refresh_tab_title(pane)
        pane.apply_theme()
        if path:
            pane.load_file(path)
        self.update_status()
        return pane

    def open_file(self, path, line=None):
        path = os.path.abspath(path)
        for pane in self.panes():
            if pane.path and os.path.abspath(pane.path) == path:
                self.notebook.select(pane)
                if line:
                    self._goto(pane, line)
                return pane
        pane = self.new_file()
        if not pane.load_file(path):
            self.notebook.forget(pane)
            pane.destroy()
            if not self.panes():
                self.new_file()
            return None
        self.refresh_tab_title(pane)
        if line:
            self._goto(pane, line)
        self.add_recent(path)
        return pane

    def _goto(self, pane, line):
        pane.text.mark_set("insert", "%d.0" % line)
        pane.text.see("insert")
        pane.text.tag_remove("find_cur", "1.0", "end")
        pane.text.tag_add("find_cur", "%d.0" % line, "%d.0 lineend" % line)
        pane.text.focus_set()
        self.refresh_cursor(pane)

    def open_dialog(self):
        path = filedialog.askopenfilename(
            title="Open file",
            initialdir=self._initial_dir(),
            filetypes=[("All files", "*.*")],
        )
        if path:
            self.open_file(path)

    def _initial_dir(self):
        pane = self.current
        if pane and pane.path:
            return os.path.dirname(pane.path)
        if self.cfg.get("recent"):
            d = os.path.dirname(self.cfg["recent"][0])
            if os.path.isdir(d):
                return d
        return os.path.expanduser("~")

    def add_recent(self, path):
        path = os.path.abspath(path)
        if path in self.recent:
            self.recent.remove(path)
        self.recent.insert(0, path)
        self.recent = self.recent[:12]
        self.cfg["recent"] = self.recent
        self._rebuild_recent_menu()

    def _rebuild_recent_menu(self):
        self.m_recent.delete(0, "end")
        if not self.recent:
            self.m_recent.add_command(label="(empty)", state="disabled")
            return
        for path in self.recent:
            self.m_recent.add_command(
                label="%s  —  %s" % (os.path.basename(path), os.path.dirname(path)),
                command=lambda p=path: self.open_file(p) if os.path.exists(p)
                else messagebox.showwarning(APP_NAME, "File no longer exists:\n%s" % p),
            )

    def update_window_title(self):
        pane = self.current
        if pane is None:
            self.title("%s — %s" % (APP_NAME, APP_VENDOR))
            return
        name = os.path.basename(pane.path) if pane.path else "untitled"
        self.title("%s%s — %s" % (name, " •" if pane.dirty else "", APP_NAME))

    def open_config_folder(self):
        try:
            os.makedirs(CONFIG_DIR, exist_ok=True)
            subprocess.Popen(["xdg-open", CONFIG_DIR],
                             stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            self.set_message("Settings: %s" % CONFIG_FILE)
        except Exception:
            messagebox.showinfo(APP_NAME, "Settings file:\n%s" % CONFIG_FILE)

    def refresh_tab_title(self, pane):
        try:
            idx = self.notebook.index(pane)
        except Exception:
            return
        name = os.path.basename(pane.path) if pane.path else "untitled"
        self.notebook.tab(idx, text=("● " if pane.dirty else "   ") + name + "   ")
        self.update_window_title()

    def update_tab_titles(self):
        for pane in self.panes():
            self.refresh_tab_title(pane)

    def close_tab(self, pane=None):
        pane = pane or self.current
        if pane is None:
            return
        if pane.dirty:
            self.notebook.select(pane)
            ans = messagebox.askyesnocancel(
                APP_NAME, "Save changes to %s?" % (os.path.basename(pane.path) if pane.path else "untitled"))
            if ans is None:
                return
            if ans:
                if not self.save_file(pane):
                    return
        idx = self.notebook.index(pane)
        self.notebook.forget(idx)
        pane.destroy()
        if not self.panes():
            self.new_file()
        self.update_window_title()
        self.update_status()

    def _cycle_tab(self, delta):
        tabs = self.notebook.tabs()
        if not tabs:
            return
        idx = self.notebook.index(self.notebook.select())
        self.notebook.select(tabs[(idx + delta) % len(tabs)])
        self.current.text.focus_set()
        return "break"

    def _tab_menu(self, event):
        try:
            idx = self.notebook.index("@%d,%d" % (event.x, event.y))
        except Exception:
            return
        pane = self.notebook.nametowidget(self.notebook.tabs()[idx])
        m = tk.Menu(self, tearoff=0)
        t = self.theme
        m.configure(bg=t["panel_bg"], fg=t["fg"], activebackground=t["accent"],
                    activeforeground="#fff", bd=0)
        m.add_command(label="Close", command=lambda: self.close_tab(pane))
        m.add_command(label="Close Others", command=lambda: self._close_others(pane))
        m.add_command(label="Save", command=lambda: self.save_file(pane))
        m.add_command(label="Copy Path", command=lambda: self._copy_path(pane))
        m.add_separator()
        m.add_command(label="Reveal in File Manager",
                      command=lambda: self._reveal(pane))
        m.tk_popup(event.x_root, event.y_root)

    def _close_others(self, keep):
        for pane in self.panes():
            if pane is not keep:
                self.close_tab(pane)

    def _copy_path(self, pane):
        if pane.path:
            self.clipboard_clear()
            self.clipboard_append(pane.path)
            self.set_message("Path copied")

    def _reveal(self, pane):
        if not pane.path:
            return
        folder = os.path.dirname(pane.path)
        for cmd in (["xdg-open", folder],):
            if shutil.which(cmd[0]):
                subprocess.Popen(cmd, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
                return

    def _on_tab_changed(self, event=None):
        pane = self.current
        if pane is not None:
            pane.text.focus_set()
        self.update_window_title()
        self.update_status()

    # -- saving -------------------------------------------------------------
    def save_file(self, pane=None):
        pane = pane or self.current
        if pane is None:
            return False
        if not pane.path:
            return self.save_as(pane)
        ok = pane.save_to(pane.path)
        if ok:
            self.add_recent(pane.path)
            self.refresh_tab_title(pane)
            self.set_message("Saved %s" % os.path.basename(pane.path))
        return ok

    def save_as(self, pane=None):
        pane = pane or self.current
        if pane is None:
            return False
        path = filedialog.asksaveasfilename(
            title="Save as", initialdir=self._initial_dir(),
            initialfile=os.path.basename(pane.path) if pane.path else "untitled.txt",
            filetypes=[("All files", "*.*")],
        )
        if not path:
            return False
        if pane.save_to(path):
            self.add_recent(path)
            self.refresh_tab_title(pane)
            self.set_message("Saved %s" % os.path.basename(path))
            return True
        return False

    def set_language(self, key):
        pane = self.current
        if pane is None:
            return
        pane.lang = LANGUAGES[key]
        pane.highlight_visible()
        self.update_status()
        self.set_message("Language: %s" % pane.lang["name"])

    # -- permission help ----------------------------------------------------
    def explain_permissions(self, path, saving=True, readonly=False):
        """Explain a permission problem in plain language and offer the fix."""
        folder = os.path.dirname(path) or "."
        user = os.environ.get("USER") or os.environ.get("LOGNAME") or "$USER"
        owner = "root"
        try:
            import pwd
            owner = pwd.getpwuid(os.stat(folder).st_uid).pw_name
        except Exception:
            pass
        if readonly:
            headline = "This location is read-only (for example a mounted ISO or a CD)."
            fix = "sudo mount -o remount,rw %s" % folder
        elif saving:
            headline = ("That file or folder belongs to %s, so your user (%s) has no write "
                        "permission." % (owner, user))
            fix = "sudo chown -R %s:%s '%s'" % (user, user, folder)
        else:
            headline = ("The file belongs to %s, so your user (%s) cannot read it."
                        % (owner, user))
            fix = "sudo chown %s:%s '%s'" % (user, user, path)

        body = (
            "Porag Codes could not %s:\n\n    %s\n\n%s\n\n"
            "FIX 1 - take ownership of the folder (copy & paste in a terminal):\n\n"
            "    %s\n\n"
            "FIX 2 - keep your code where you have rights (recommended):\n\n"
            "    %s\n\n"
            "Folders such as /usr, /etc, /opt, /var and /root always need administrator\n"
            "rights. Save your own programs in your home folder instead, e.g.\n"
            "~/Documents/mycode/ ."
            % ("save" if saving else "open", path, headline, fix,
               "File > Save As... and pick your home folder" if saving
               else "copy the file into your home folder first:  cp '%s' ~/" % path)
        )

        t = self.theme
        win = tk.Toplevel(self)
        win.title("Permission problem - %s" % APP_NAME)
        win.configure(bg=t["bg"])
        win.transient(self)
        frame = tk.Frame(win, bg=t["bg"], padx=16, pady=14)
        frame.pack(fill="both", expand=True)
        tk.Label(frame, text="Permission denied", bg=t["bg"], fg=t["syntax"]["keyword"][0],
                 font=(self.font_family, 13, "bold"), anchor="w").pack(fill="x")
        txt = tk.Text(frame, width=76, height=20, bd=0, highlightthickness=1,
                      highlightbackground=t["border"], bg=t["panel_bg"], fg=t["fg"],
                      font=self.font_small, padx=10, pady=8, wrap="word")
        txt.pack(fill="both", expand=True, pady=(8, 10))
        txt.insert("1.0", body)
        txt.configure(state="disabled")

        row = tk.Frame(frame, bg=t["bg"])
        row.pack(fill="x")

        def copy_cmd():
            self.clipboard_clear()
            self.clipboard_append(fix)
            self.set_message("Command copied to clipboard")

        def save_elsewhere():
            win.destroy()
            pane = self.current
            if pane is not None:
                self.save_as(pane)

        for text, cmd, side in (("Close", win.destroy, "right"),
                                ("Copy fix command", copy_cmd, "right")):
            b = tk.Button(row, text=text, command=cmd, bg=t["border"], fg=t["fg"],
                          activebackground=t["accent"], activeforeground="#ffffff",
                          relief="flat", bd=0, padx=14, pady=4)
            b.pack(side=side, padx=(6, 0))
        if saving:
            b = tk.Button(row, text="Save As...", command=save_elsewhere, bg=t["accent"],
                          fg="#ffffff", activebackground=t["border"],
                          relief="flat", bd=0, padx=14, pady=4)
            b.pack(side="left")
        win.bind("<Escape>", lambda e: win.destroy())
        win.update_idletasks()
        x = self.winfo_rootx() + (self.winfo_width() - win.winfo_width()) // 2
        y = self.winfo_rooty() + 120
        win.geometry("+%d+%d" % (max(0, x), max(0, y)))

    # -- view toggles -------------------------------------------------------
    def toggle_line_numbers(self):
        self.cfg["show_line_numbers"] = self.var_lines.get()
        for pane in self.panes():
            pane.redraw_gutter()

    def toggle_wrap(self):
        self.cfg["wrap"] = self.var_wrap.get()
        for pane in self.panes():
            pane.set_wrap(self.cfg["wrap"])

    def toggle_current_line(self):
        self.cfg["highlight_current_line"] = self.var_curline.get()
        for pane in self.panes():
            pane.update_current_line()

    def toggle_autocomplete(self):
        self.cfg["autocomplete"] = self.var_autocomplete.get()
        if not self.cfg["autocomplete"]:
            self.hide_completion()

    def change_font(self, delta):
        size = int(self.font.cget("size"))
        if delta == 0:
            size = int(DEFAULT_CONFIG["font_size"])
        size = max(7, min(40, size + delta))
        self.cfg["font_size"] = size
        self._init_fonts()
        self._refresh_metrics()
        for pane in self.panes():
            pane.apply_theme()
        self.apply_theme()
        self.set_message("Font size %d" % size)

    def toggle_fullscreen(self):
        self.attributes("-fullscreen", not self.attributes("-fullscreen"))

    # -- status -------------------------------------------------------------
    def update_status(self):
        pane = self.current
        if pane is None:
            return
        try:
            line, col = pane.text.index("insert").split(".")
        except Exception:
            line, col = "1", "0"
        sel = ""
        if pane.text.tag_ranges("sel"):
            try:
                a = pane.text.index("sel.first")
                b = pane.text.index("sel.last")
                n = len(pane.text.get(a, b))
                sel = "   •   %d selected" % n
            except Exception:
                sel = ""
        total_lines = pane.text.index("end-1c").split(".")[0]
        indent = "Spaces: %d" % self.cfg["tab_width"]
        self.status_left.configure(text="Ln %s, Col %s   •   %s lines   •   %s%s"
                                        % (line, str(int(col) + 1), total_lines, indent, sel))
        self.lbl_lang.configure(text=pane.lang["name"])
        mode = "LF · UTF-8"
        self.status_mid.configure(text=mode)
        name = os.path.basename(pane.path) if pane.path else "untitled"
        self.status_right.configure(
            text="%s%s   •   %s v%s" % (name, " (unsaved)" if pane.dirty else "",
                                        APP_NAME, APP_VERSION))

    def refresh_cursor(self, pane=None):
        pane = pane or self.current
        if pane is None:
            return
        pane.update_current_line()
        pane.match_bracket()
        pane.redraw_gutter()
        self.update_status()

    def set_message(self, text, timeout=4000):
        self.status_right.configure(text=text)
        if self.message_job:
            try:
                self.after_cancel(self.message_job)
            except Exception:
                pass
        self.message_job = self.after(timeout, self.update_status)

    # -- autocomplete -------------------------------------------------------
    def maybe_complete(self, pane, sym):
        if not self.cfg["autocomplete"] or pane is None:
            return
        ch = pane.text.get("%s-1c" % "insert", "insert")
        if not (ch.isalnum() or ch in "_"):
            self.hide_completion()
            return
        word, start, end = pane.completion_prefix()
        if len(word) < 2:
            self.hide_completion()
            return
        self.show_completion(pane, prefix=word, word_start=start, word_end=end)

    def show_completion(self, pane, force=False, prefix=None, word_start=None, word_end=None):
        if pane is None or not self.cfg["autocomplete"]:
            return
        if prefix is None:
            word, start, end = pane.completion_prefix()
            word_start, word_end, prefix = start, end, word
        items = self._candidates(pane, prefix or "", force)
        if not items:
            self.hide_completion()
            return
        if len(items) == 1 and items[0][0].lower() == (prefix or "").lower():
            self.hide_completion()
            return
        self._comp_pane = pane
        self._comp_start = word_start
        self._comp_end = word_end
        self.completion.show(items, prefix or "", word_start)

    def _candidates(self, pane, prefix, force):
        seen = {}
        low = prefix.lower()
        lang = pane.lang

        def add(word, kind="w"):
            if not word or word in seen:
                return
            if low and not word.lower().startswith(low):
                return
            if word == prefix:
                return
            seen[word] = kind

        for name in lang["keywords"]:
            add(name, "k")
        for name in lang["builtins"]:
            add(name, "b")
        for name in lang["types"]:
            add(name, "t")
        for name in lang["constants"]:
            add(name, "c")
        for name in lang.get("snippets", {}):
            add(name, "s")
        if force or len(low) >= 1:
            for word in pane.words():
                if len(word) > 1 and word != prefix:
                    add(word, "w")
        ordered = sorted(seen.items(), key=lambda kv: (
            {"k": 0, "s": 1, "t": 2, "b": 3, "c": 4, "w": 5}.get(kv[1], 6),
            kv[0].lower()))
        return [(w, k) for w, k in ordered][:60]

    @property
    def completion_active(self):
        return self.completion.active

    def completion_move(self, delta):
        self.completion.move(delta)

    def completion_accept(self):
        if not self.completion.active:
            return
        item = self.completion.selected()
        pane = self._comp_pane
        self.hide_completion()
        if item is None or pane is None:
            return
        word, kind = item
        t = pane.text
        t.edit_separator()
        t.delete(self._comp_start, self._comp_end)
        if kind == "s":
            body = pane.lang.get("snippets", {}).get(word, word)
            if "$0" in body:
                before, after = body.split("$0", 1)
                t.insert("insert", before)
                pos = t.index("insert")
                t.insert("insert", after)
                t.mark_set("insert", pos)
            else:
                t.insert("insert", body)
                if "\n" in body:
                    anchor = t.index("insert")
                    t.mark_set("insert", anchor + "-%dc-%dlines" % (len(body), len(body.split("\n")) - 1))
                    t.mark_set("insert", "insert lineend")
        else:
            t.insert("insert", word)
        t.edit_separator()
        pane.schedule_highlight()
        self.refresh_cursor(pane)

    def hide_completion(self):
        self.completion.hide()
        self._comp_pane = None

    # -- find ---------------------------------------------------------------
    def show_find(self, replace=False):
        if self.find_dialog is not None and self.find_dialog.winfo_exists():
            dlg = self.find_dialog
            if getattr(dlg, "is_replace", False) == replace:
                dlg.pane = self.current
                dlg.lift()
                dlg.focus_force()
                dlg.highlight_all()
                return dlg
            dlg.destroy()
            self.find_dialog = None
        self.find_dialog = FindDialog(self, replace=replace)
        self.find_dialog.is_replace = replace
        self.find_dialog.highlight_all()
        return self.find_dialog

    def clear_search_marks(self):
        for pane in self.panes():
            pane.text.tag_remove("find_all", "1.0", "end")
            pane.text.tag_remove("find_cur", "1.0", "end")

    def find_next(self):
        if self.find_dialog is not None and self.find_dialog.winfo_exists():
            self.find_dialog.find_next()
        else:
            self.show_find(False)
            self.find_dialog.find_next()

    def find_prev(self):
        if self.find_dialog is not None and self.find_dialog.winfo_exists():
            self.find_dialog.find_next(back=True)
        else:
            self.show_find(False)
            self.find_dialog.find_next(back=True)

    def goto_line(self):
        pane = self.current
        if pane is None:
            return
        total = int(pane.text.index("end-1c").split(".")[0])
        n = simpledialog.askinteger("Go to line", "Line number (1 - %d):" % total,
                                    parent=self, minvalue=1, maxvalue=total)
        if n:
            self._goto(pane, n)

    # -- run ----------------------------------------------------------------
    def toggle_output(self, show=None):
        if show is None:
            show = not self.output_frame.winfo_ismapped()
        if show:
            self.output_frame.grid()
            self.rowconfigure(2, weight=0, minsize=178)
            self.cfg["show_output"] = True
        else:
            self.output_frame.grid_remove()
            self.rowconfigure(2, weight=0, minsize=0)
            self.cfg["show_output"] = False

    def clear_output(self):
        self.output.configure(state="normal")
        self.output.delete("1.0", "end")
        self.output.configure(state="disabled")

    def _write_output(self, text):
        self.output.configure(state="normal")
        self.output.insert("end", text)
        self.output.see("end")
        self.output.configure(state="disabled")

    def _build_command(self, pane, path):
        lang = pane.lang
        tmpdir = tempfile.mkdtemp(prefix="poragcodes-")
        key = lang["key"]
        if key == "python":
            return [sys.executable or "python3", "-u", path], tmpdir, None
        if key == "c":
            cc = shutil.which("gcc") or shutil.which("cc")
            if not cc:
                return None, tmpdir, "No C compiler (gcc) found."
            out = os.path.join(tmpdir, "prog")
            return (["sh", "-c", '"%s" "%s" -O0 -o "%s" -lm && "%s"'
                     % (cc, path, out, out)], tmpdir, None)
        if key == "cpp":
            cc = shutil.which("g++")
            if not cc:
                return None, tmpdir, "No C++ compiler (g++) found."
            out = os.path.join(tmpdir, "prog")
            return (["sh", "-c", '"%s" "%s" -O0 -std=c++17 -o "%s" && "%s"'
                     % (cc, path, out, out)], tmpdir, None)
        if key == "rust":
            cc = shutil.which("rustc")
            if not cc:
                return None, tmpdir, "rustc not installed."
            out = os.path.join(tmpdir, "prog")
            return (["sh", "-c", '"%s" "%s" -o "%s" && "%s"'
                     % (cc, path, out, out)], tmpdir, None)
        if key == "go":
            if not shutil.which("go"):
                return None, tmpdir, "go toolchain not installed."
            return ["go", "run", path], tmpdir, None
        if key == "java":
            if not shutil.which("javac"):
                return None, tmpdir, "javac not installed."
            cls = os.path.splitext(os.path.basename(path))[0]
            return (["sh", "-c", 'javac -d "%s" "%s" && java -cp "%s" %s'
                     % (tmpdir, path, tmpdir, cls)], tmpdir, None)
        if key == "csharp":
            if shutil.which("dotnet"):
                return ["sh", "-c", 'cd "%s" && dotnet run --project . ' % tmpdir], tmpdir, None
            return None, tmpdir, "dotnet SDK not installed."
        if key == "pascal":
            if shutil.which("fpc"):
                out = os.path.join(tmpdir, "prog")
                return (["sh", "-c", 'fpc -o"%s" "%s" >/dev/null && "%s"' % (out, path, out)],
                        tmpdir, None)
            return None, tmpdir, "Free Pascal (fpc) not installed."
        if key in ("shell",):
            return ["bash", path], tmpdir, None
        if key in ("javascript",) and shutil.which("node"):
            return ["node", path], tmpdir, None
        if key == "ruby" and shutil.which("ruby"):
            return ["ruby", path], tmpdir, None
        if key == "perl" and shutil.which("perl"):
            return ["perl", path], tmpdir, None
        if key == "php" and shutil.which("php"):
            return ["php", path], tmpdir, None
        if key == "lua" and shutil.which("lua"):
            return ["lua", path], tmpdir, None
        return None, tmpdir, "No run configuration for %s." % lang["name"]

    def run_current(self):
        pane = self.current
        if pane is None:
            return
        if not pane.path:
            if not self.save_as(pane):
                return
        elif pane.dirty:
            self.save_file(pane)
        path = pane.path
        cmd, tmpdir, problem = self._build_command(pane, path)
        self.toggle_output(True)
        self.clear_output()
        if cmd is None:
            self.set_message(problem)
            self._write_output("⚠  %s\n" % problem)
            self._write_output("   Tip: install the compiler/interpreter, or use "
                               "Run ▸ Run in Terminal.\n")
            return
        self._write_output("❯ %s\n\n" % " ".join(cmd))
        self.stop_run(silent=True)
        try:
            self._proc = subprocess.Popen(
                cmd, cwd=os.path.dirname(path) or ".", stdout=subprocess.PIPE,
                stderr=subprocess.STDOUT, stdin=subprocess.PIPE,
                bufsize=0, preexec_fn=os.setsid,
            )
        except Exception as exc:
            self._write_output("Failed to start: %s\n" % exc)
            self._proc = None
            return
        self._queue = []
        self._user_stopped = False
        proc = self._proc
        self._set_input_state(True)

        def reader():
            """Stream stdout in chunks so prompts without a newline appear at once."""
            decoder = codecs.getincrementaldecoder("utf-8")("replace")
            try:
                fd = proc.stdout.fileno()
                while True:
                    try:
                        chunk = os.read(fd, 4096)
                    except OSError:
                        break
                    if not chunk:
                        break
                    text = decoder.decode(chunk)
                    if text:
                        self._queue.append(text)
                tail = decoder.decode(b"", True)
                if tail:
                    self._queue.append(tail)
            except Exception:
                pass
            try:
                code = proc.wait()
            except Exception:
                code = -1
            if getattr(self, "_user_stopped", False):
                pass                      # stop_run() already printed the notice
            elif code < 0:
                self._queue.append("\n── process terminated by signal %d ──\n" % -code)
            else:
                self._queue.append("\n── process finished with exit code %d ──\n" % code)

        self._reader = threading.Thread(target=reader, daemon=True)
        self._reader.start()
        self.after(60, self._drain_output)
        self.set_message("Running %s …" % os.path.basename(path))

    def _set_input_state(self, running):
        """Enable or grey out the stdin line of the output panel."""
        t = self.theme
        try:
            if running:
                self.input_entry.configure(state="normal", bg=t["border"], fg=t["fg"],
                                           insertbackground=t["caret"],
                                           highlightbackground=t["border"],
                                           highlightcolor=t["accent"],
                                           disabledbackground=t["border"])
                self.input_hint.configure(text="type input, press Enter",
                                          fg=t["panel_fg"])
                self.input_prompt.configure(text="›", fg=t["accent"])
                self.input_entry.focus_set()
            else:
                self.input_var.set("")
                self.input_entry.configure(state="disabled", bg=t["panel_bg"],
                                           disabledbackground=t["panel_bg"],
                                           highlightbackground=t["panel_bg"])
                self.input_hint.configure(text="")
                self.input_prompt.configure(text="›", fg=t["gutter_fg"])
        except Exception:
            pass

    def send_input(self, event=None):
        """Forward one line of text to the running program's stdin."""
        proc = self._proc
        text = self.input_var.get()
        self.input_var.set("")
        if proc is None or proc.poll() is not None or proc.stdin is None:
            self._write_output("\n(no process is running — press F5 to run the file)\n")
            return "break"
        try:
            proc.stdin.write((text + "\n").encode("utf-8"))
            proc.stdin.flush()
            self._write_output(text + "\n")
        except (BrokenPipeError, OSError, ValueError):
            self._write_output("\n(program is no longer reading input)\n")
        return "break"

    def _drain_output(self):
        if self._queue:
            chunk = "".join(self._queue)
            self._queue = []
            self._write_output(chunk)
        proc = self._proc
        if proc is None:
            return
        running = proc.poll() is None
        reader_alive = self._reader is not None and self._reader.is_alive()
        if running or reader_alive:
            self.after(80, self._drain_output)
        else:
            if self._queue:
                self._write_output("".join(self._queue))
                self._queue = []
            self._close_stdin()
            self._proc = None
            self._set_input_state(False)
            pane = self.current
            if pane is not None:            # give the keyboard back to the editor
                pane.text.focus_set()
            self.set_message("Finished")
            self.update_status()

    def _close_stdin(self):
        proc = self._proc
        if proc is not None and proc.stdin is not None:
            try:
                proc.stdin.close()
            except Exception:
                pass

    def stop_run(self, silent=False):
        proc = self._proc
        self._user_stopped = not silent
        if proc is not None and proc.poll() is None:
            try:
                os.killpg(os.getpgid(proc.pid), 15)
            except Exception:
                try:
                    proc.terminate()
                except Exception:
                    pass
            self._close_stdin()
            if not silent:
                self._write_output("\n■ stopped\n")
                self.set_message("Stopped")
        self._proc = None
        self._set_input_state(False)
        if not silent:
            pane = self.current
            if pane is not None:
                pane.text.focus_set()

    def run_in_terminal(self):
        pane = self.current
        if pane is None or not pane.path:
            return
        if pane.dirty:
            self.save_file(pane)
        cmd, tmpdir, problem = self._build_command(pane, pane.path)
        if cmd is None:
            messagebox.showinfo(APP_NAME, problem)
            return
        term = None
        for name in ("x-terminal-emulator", "gnome-terminal", "konsole", "xfce4-terminal",
                     "mate-terminal", "alacritty", "kitty", "xterm"):
            term = shutil.which(name)
            if term:
                break
        if not term:
            messagebox.showinfo(APP_NAME, "No terminal emulator found.")
            return
        base = os.path.basename(term)
        cmdline = " ".join('"%s"' % c for c in cmd)
        if base in ("gnome-terminal", "mate-terminal"):
            args = [term, "--", "bash", "-c", cmdline + "; echo; read -n1 -p 'Press any key'"]
        elif base == "xfce4-terminal":
            args = [term, "-x", "bash", "-c", cmdline + "; read -n1"]
        elif base == "konsole":
            args = [term, "-e", "bash", "-c", cmdline + "; read -n1"]
        else:
            args = [term, "-e", "bash", "-c", cmdline + "; read -n1"]
        try:
            subprocess.Popen(args, cwd=os.path.dirname(pane.path) or ".")
        except Exception as exc:
            messagebox.showerror(APP_NAME, "Could not launch terminal:\n%s" % exc)

    # -- help ---------------------------------------------------------------
    def show_shortcuts(self):
        text = """File
  Ctrl+N            New file
  Ctrl+O            Open file
  Ctrl+S            Save                Ctrl+Shift+S   Save as
  Ctrl+W            Close tab           Ctrl+Q         Quit

Editing
  Ctrl+Z / Ctrl+Y   Undo / Redo
  Ctrl+D            Duplicate line      Ctrl+Shift+K   Delete line
  Ctrl+/            Toggle comment      Alt+↑ / Alt+↓  Move line
  Tab / Shift+Tab   Indent / Outdent    Ctrl+A         Select all
  Ctrl+Space        Autocomplete        Enter / Tab    Accept suggestion

Search & navigation
  Ctrl+F            Find                Ctrl+H         Replace
  F3 / Shift+F3     Find next / prev    Ctrl+G         Go to line
  Ctrl+Tab          Next tab

View
  Ctrl+T            Toggle Black / Light theme
  Ctrl+ + / - / 0   Zoom in / out / reset
  Ctrl+J            Show or hide output panel
  F11               Full screen

Run
  F5                Run current file    Shift+F5       Stop

Tip: highlight a few lines before pressing Tab to indent a block."""
        win = tk.Toplevel(self)
        win.title("Keyboard Shortcuts — %s" % APP_NAME)
        t = self.theme
        win.configure(bg=t["bg"])
        txt = tk.Text(win, width=64, height=30, bd=0, padx=14, pady=12,
                      bg=t["bg"], fg=t["fg"], font=self.font_small,
                      highlightthickness=0)
        txt.pack(fill="both", expand=True)
        txt.insert("1.0", text)
        txt.configure(state="disabled")
        win.bind("<Escape>", lambda e: win.destroy())
        txt.focus_set()

    def show_about(self):
        win = tk.Toplevel(self)
        win.title("About %s" % APP_NAME)
        win.configure(bg=self.theme["bg"])
        win.resizable(False, False)
        win.transient(self)
        t = self.theme
        frm = tk.Frame(win, bg=t["bg"], padx=30, pady=22)
        frm.pack()

        icon = None
        for candidate in (
            "/usr/share/icons/hicolor/256x256/apps/porag-codes.png",
            "/usr/share/icons/hicolor/128x128/apps/porag-codes.png",
            os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "assets",
                         "porag-codes-256.png"),
        ):
            try:
                if os.path.exists(candidate):
                    icon = tk.PhotoImage(file=candidate)
                    icon = icon.subsample(max(1, icon.width() // 96))
                    break
            except Exception:
                icon = None
        if icon is not None:
            lbl = tk.Label(frm, image=icon, bg=t["bg"])
            lbl.image = icon
            lbl.pack()
        else:
            tk.Label(frm, text="</>", bg=t["bg"], fg=t["accent"],
                     font=(self.font_family, 30, "bold")).pack()
        tk.Label(frm, text=APP_NAME, bg=t["bg"], fg=t["fg"],
                 font=(self.font_family, 17, "bold")).pack(pady=(6, 0))
        tk.Label(frm, text="A lightweight code editor for Linux",
                 bg=t["bg"], fg=t["panel_fg"], font=self.font_ui).pack()
        tk.Label(frm, text="Version %s   •   publisher %s" % (APP_VERSION, APP_VENDOR),
                 bg=t["bg"], fg=t["accent"], font=self.font_ui).pack(pady=(10, 2))
        tk.Label(frm, text="Python %s · Tk %s · MIT License"
                            % (sys.version.split()[0], self.tk.call("info", "patchlevel")),
                 bg=t["bg"], fg=t["panel_fg"], font=self.font_ui).pack()
        tk.Button(frm, text="Close", command=win.destroy, bg=t["accent"], fg="#ffffff",
                  activebackground=t["border"], activeforeground=t["fg"],
                  relief="flat", bd=0, padx=20, pady=5).pack(pady=(16, 0))
        win.bind("<Escape>", lambda e: win.destroy())
        win.update_idletasks()
        x = self.winfo_rootx() + (self.winfo_width() - win.winfo_width()) // 2
        y = self.winfo_rooty() + (self.winfo_height() - win.winfo_height()) // 3
        win.geometry("+%d+%d" % (max(0, x), max(0, y)))

    def _open_url(self, url):
        import webbrowser
        try:
            webbrowser.open(url)
        except Exception:
            self.set_message("Could not open browser")

    # -- shutdown -----------------------------------------------------------
    def on_close(self):
        for pane in self.panes():
            if pane.dirty:
                self.notebook.select(pane)
                name = os.path.basename(pane.path) if pane.path else "untitled"
                ans = messagebox.askyesnocancel(APP_NAME, "Save changes to %s?" % name)
                if ans is None:
                    return
                if ans and not self.save_file(pane):
                    return
        self.cfg["geometry"] = self.geometry()
        self.cfg["font_size"] = int(self.font.cget("size"))
        self.cfg["theme"] = self.theme_key
        save_config(self.cfg)
        self.stop_run(silent=True)
        self.destroy()


def main(argv):
    if "--version" in argv or "-v" in argv:
        print("%s %s — lightweight code editor by %s" % (APP_NAME, APP_VERSION, APP_VENDOR))
        return 0
    if "--help" in argv or "-h" in argv:
        print("Usage: poragcodes [FILE[:LINE]]\n\n%s %s — %s"
          % (APP_NAME, APP_VERSION, APP_VENDOR))
        return 0
    if "--license" in argv:
        print("MIT License — Copyright (c) 2026 %s" % APP_VENDOR)
        return 0
    args = [a for a in argv[1:] if not a.startswith("-")]
    path, line = None, None
    if args:
        path = args[0]
        if ":" in path and os.path.exists(path.split(":")[0]):
            path, _, ln = path.rpartition(":")
            if ln.isdigit():
                line = int(ln)
    try:
        app = App(path)
    except tk.TclError as exc:
        print("%s needs a graphical display: %s" % (APP_NAME, exc), file=sys.stderr)
        return 1
    if line:
        app.after(120, lambda: app._goto(app.current, line))
    app.mainloop()
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
