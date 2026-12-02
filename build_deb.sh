#!/bin/bash
# Build porag-codes_<version>_all.deb from this repository.
# Usage: ./build_deb.sh          -> writes porag-codes_<ver>_all.deb into the repo root
set -e
cd "$(dirname "$0")"

PKG=porag-codes
BIN=poragcodes
VER=$(grep -m1 '^APP_VERSION = ' src/poragcodes.py | cut -d'"' -f2)
MAINT="Porag Apps <porag@poragapps.com>"
ROOT=build/${PKG}_${VER}_all
OUT="$(pwd)/${PKG}_${VER}_all.deb"

if [ -z "$VER" ]; then
    echo "error: cannot read APP_VERSION from src/poragcodes.py" >&2
    exit 1
fi

rm -rf build
mkdir -p "$ROOT"/DEBIAN
mkdir -p "$ROOT"/usr/bin
mkdir -p "$ROOT"/usr/lib/$PKG
mkdir -p "$ROOT"/usr/share/applications
mkdir -p "$ROOT"/usr/share/doc/$PKG
mkdir -p "$ROOT"/usr/share/man/man1
for s in 32 48 64 128 256; do
  mkdir -p "$ROOT/usr/share/icons/hicolor/${s}x${s}/apps"
  cp assets/porag-codes-${s}.png "$ROOT/usr/share/icons/hicolor/${s}x${s}/apps/porag-codes.png"
done
mkdir -p "$ROOT"/usr/share/icons/hicolor/scalable/apps
cp assets/porag-codes.svg "$ROOT/usr/share/icons/hicolor/scalable/apps/porag-codes.svg"

install -m 0644 src/poragcodes.py              "$ROOT/usr/lib/$PKG/poragcodes.py"
install -m 0755 packaging/poragcodes.launcher  "$ROOT/usr/bin/$BIN"
install -m 0644 packaging/porag-codes.desktop  "$ROOT/usr/share/applications/porag-codes.desktop"
install -m 0644 packaging/README.md             "$ROOT/usr/share/doc/$PKG/README.md"
install -m 0644 README.md                       "$ROOT/usr/share/doc/$PKG/UPSTREAM-README.md" 2>/dev/null || true
install -m 0644 CHANGELOG.md                    "$ROOT/usr/share/doc/$PKG/changelog.md" 2>/dev/null || true
install -m 0644 LICENSE                         "$ROOT/usr/share/doc/$PKG/LICENSE" 2>/dev/null || true
gzip -9n -c packaging/poragcodes.1 > "$ROOT/usr/share/man/man1/$BIN.1.gz"
chmod 0644 "$ROOT/usr/share/man/man1/$BIN.1.gz"

# Debian changelog (newest first, rendered from CHANGELOG.md)
{
  for v in 2.0.1 2.0.0 1.1.1 1.1.0 1.0.0; do
    echo "$PKG ($v) unstable; urgency=medium"
    echo
    body=$(awk -v ver="$v" '
      $0 ~ ("^## \\[" ver "\\]") { inside = 1; next }
      inside && /^## \[/            { exit }
      inside && /^### /              { next }
      inside && /^- /                { sub(/^- /, "  * "); print; next }
      inside && /^[ \t]+[^ \t]/     { sub(/^[ \t]+/, "    "); print; next }
      inside && /^[ \t]*$/          { print "  ."; next }
    ' CHANGELOG.md 2>/dev/null)
    body=$(printf '%s\n' "$body" | sed '/^[[:space:]]*\.[[:space:]]*$/d')
    if [ -z "$body" ]; then
      echo "  * Release $v."
    else
      printf '%s\n' "$body"
    fi
    echo
    echo " -- $MAINT  $(date -R)"
    echo
  done
} | gzip -9n > "$ROOT/usr/share/doc/$PKG/changelog.gz"

cat > "$ROOT/usr/share/doc/$PKG/copyright" << EOT
Format: https://www.debian.org/doc/packaging-manuals/copyright-format/1.0/
Upstream-Name: Porag Codes
Upstream-Contact: Porag Apps <porag@poragapps.com>
Source: https://github.com/poragme/Porag_codes

Files: *
Copyright: 2026 Porag Apps
License: MIT
 Permission is hereby granted, free of charge, to any person obtaining a copy
 of this software and associated documentation files (the "Software"), to deal
 in the Software without restriction, including without limitation the rights
 to use, copy, modify, merge, publish, distribute, sublicense, and/or sell
 copies of the Software, and to permit persons to whom the Software is
 furnished to do so, subject to the following conditions:
 .
 The above copyright notice and this permission notice shall be included in
 all copies or substantial portions of the Software.
 .
 THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR
 IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,
 FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE
 AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER
 LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM,
 OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN
 THE SOFTWARE.
EOT

SIZE=$(du -sk --exclude=DEBIAN "$ROOT" | cut -f1)
cat > "$ROOT/DEBIAN/control" << EOT
Package: $PKG
Version: $VER
Section: editors
Priority: optional
Architecture: all
Installed-Size: $SIZE
Depends: python3 (>= 3.8), python3-tk
Recommends: x-terminal-emulator, xdg-utils
Suggests: gcc, g++, golang-go, rustc, nodejs, ruby, perl, default-jdk, fpc, lua5.4
Maintainer: $MAINT
Replaces: code-in (<< 2.0.0)
Conflicts: code-in (<< 2.0.0)
Provides: code-in
Description: lightweight code editor for Linux
 Porag Codes is a fast, dependency-light code editor written in Python 3 and
 Tk. It provides tabs, syntax highlighting for more than 25 languages, live
 autocomplete, Black and Light themes, find and replace with regular
 expressions, and one-keystroke execution of the current file (Python, C,
 C++, Go, Rust, Java, Bash, Node, Ruby, Perl, PHP, Pascal, Lua) inside an
 embedded output panel with interactive input.
 .
 Published by Porag Apps. This package replaces the former "code-in" package.
EOT

cat > "$ROOT/DEBIAN/postinst" << 'EOT'
#!/bin/sh
set -e
if command -v update-desktop-database >/dev/null 2>&1; then
    update-desktop-database -q /usr/share/applications || true
fi
if command -v gtk-update-icon-cache >/dev/null 2>&1; then
    gtk-update-icon-cache -q -t -f /usr/share/icons/hicolor || true
fi
if command -v update-mime-database >/dev/null 2>&1; then
    update-mime-database /usr/share/mime || true
fi
exit 0
EOT
cat > "$ROOT/DEBIAN/postrm" << 'EOT'
#!/bin/sh
set -e
if [ "$1" = "remove" ] || [ "$1" = "purge" ]; then
    if command -v update-desktop-database >/dev/null 2>&1; then
        update-desktop-database -q /usr/share/applications || true
    fi
    if command -v gtk-update-icon-cache >/dev/null 2>&1; then
        gtk-update-icon-cache -q -t -f /usr/share/icons/hicolor || true
    fi
fi
exit 0
EOT
chmod 0755 "$ROOT/DEBIAN/postinst" "$ROOT/DEBIAN/postrm"

(cd "$ROOT" && find usr -type f -exec md5sum {} + | sort -k2 > DEBIAN/md5sums)
chmod 0644 "$ROOT/DEBIAN/md5sums" "$ROOT/DEBIAN/control"

dpkg-deb --root-owner-group -Zxz --build "$ROOT" "$OUT" >/dev/null
echo "built: $OUT"
ls -lh "$OUT"
