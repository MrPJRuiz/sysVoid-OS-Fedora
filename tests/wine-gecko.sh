#!/usr/bin/env bash
# Run offline under Plasma with the x86 and x64 builds of WineGeckoTest.c.
set -euo pipefail
[[ $EUID != 0 ]]
test -s /usr/share/wine/gecko/wine-gecko-2.47.4-x86/xul.dll
test -s /usr/share/wine/gecko/wine-gecko-2.47.4-x86_64/xul.dll
test -f "${1:?path to x86 test executable}"
test -f "${2:?path to x64 test executable}"
export WINEDEBUG=-all
export WINEPREFIX
WINEPREFIX=$(mktemp -d)
trap 'wineserver -k || true; rm -rf -- "$WINEPREFIX"' EXIT
timeout 120 wine "$1" | tr -d '\r' | grep -Fx 'Wine Gecko OK (32-bit)'
timeout 60 wine "$2" | tr -d '\r' | grep -Fx 'Wine Gecko OK (64-bit)'
