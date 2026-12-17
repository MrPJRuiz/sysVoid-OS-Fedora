#!/usr/bin/env bash
# Run from a normal Plasma session. Keep the user's Wine prefix untouched.
set -euo pipefail
[[ $EUID != 0 ]]
[[ $(wine --version) == wine-12.0-rc2 ]]
rpm -q winehq-devel-12.0.rc2-1.1.x86_64 wine-devel-12.0.rc2-1.1.x86_64
export WINEPREFIX
WINEPREFIX=$(mktemp -d)
trap 'wineserver -k || true; rm -rf -- "$WINEPREFIX"' EXIT
export WINEDEBUG=-all
for arch in x86_64 i386; do
    cmd=/opt/wine-devel/lib64/wine/$arch-windows/cmd.exe
    test -f "$cmd"
    timeout 90 wine "$cmd" /c echo "sysvoid-$arch" | tr -d '\r' | grep -Fx "sysvoid-$arch"
done
