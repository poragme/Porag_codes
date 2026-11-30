#!/bin/bash
# Porag Codes (Porag Apps) — installer helper for the .deb package.
# Usage:  bash install.sh [path/to/porag-codes_x.y.z_all.deb]
# It finds the package, checks python3-tk, and installs with the rights it has.

set -u
PKG_NAME="porag-codes"
SELF_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"

say()  { printf '\033[1;34m==>\033[0m %s\n' "$*"; }
warn() { printf '\033[1;33m!!\033[0m %s\n' "$*"; }
die()  { printf '\033[1;31mxx\033[0m %s\n' "$*" >&2; exit 1; }

# ---------- 1. locate the .deb -------------------------------------------------
DEB="${1:-}"
if [ -z "$DEB" ]; then
    for candidate in \
        "$SELF_DIR"/porag-codes_*_all.deb \
        "$HOME/Downloads"/porag-codes_*_all.deb \
        "$HOME/Desktop"/porag-codes_*_all.deb \
        "$HOME"/porag-codes_*_all.deb
    do
        [ -f "$candidate" ] && DEB="$candidate" && break
    done
fi
if [ -z "$DEB" ] || [ ! -f "$DEB" ]; then
    warn "No .deb next to this script. Download it from the Releases page:"
    warn "  https://github.com/poragme/Porag_codes/releases"
    warn "or build it with ./build_deb.sh. Searching your home folder..."
    DEB="$(find "$HOME" -maxdepth 3 -name 'porag-codes_*_all.deb' -print -quit 2>/dev/null)"
fi
[ -n "$DEB" ] && [ -f "$DEB" ] || die "No porag-codes_*.deb found. Put the file in ~/Downloads and run this again,
   or pass the path:  bash install.sh /path/to/porag-codes_2.0.0_all.deb"

DEB="$(cd "$(dirname "$DEB")" && pwd)/$(basename "$DEB")"
say "Package : $DEB"
say "Size    : $(du -h "$DEB" | cut -f1)"

# a .deb only has to be readable (0644) — fix it if the copy lost its permissions
[ -r "$DEB" ] || die "Cannot read $DEB — fix with: sudo chown $USER:$USER '$DEB' && chmod 644 '$DEB'"

# ---------- 2. pick the privilege tool ----------------------------------------
if [ "$(id -u)" -eq 0 ]; then
    RUN=""
elif command -v sudo >/dev/null 2>&1; then
    RUN="sudo"
elif command -v pkexec >/dev/null 2>&1; then
    RUN="pkexec"
elif command -v doas >/dev/null 2>&1; then
    RUN="doas"
else
    die "No sudo / pkexec / doas available. Open a terminal as root and run:
   apt install '$DEB'"
fi
say "Elevation: ${RUN:-already root}"

# ---------- 3. install ---------------------------------------------------------
if command -v apt >/dev/null 2>&1; then
    say "Installing with apt (this also downloads python3-tk if needed)..."
    $RUN apt install -y "$DEB" || {
        warn "apt failed — retrying with dpkg + dependency repair"
        $RUN dpkg -i "$DEB" || true
        $RUN apt-get -f install -y
    }
else
    say "apt not found, using dpkg..."
    $RUN dpkg -i "$DEB" || die "dpkg failed. This package is for Debian/Ubuntu based systems."
fi

# ---------- 4. verify ----------------------------------------------------------
if command -v poragcodes >/dev/null 2>&1; then
    say "Installed: $(poragcodes --version)"
    say "Launch 'Porag Codes' from your application menu, or type:  poragcodes"
    if ! python3 -c 'import tkinter' >/dev/null 2>&1; then
        warn "python3-tk is still missing — install it with: $RUN apt install python3-tk"
    fi
else
    warn "Installed, but 'poragcodes' is not on PATH yet. Try: hash -r ; poragcodes --version"
fi
