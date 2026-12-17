#!/usr/bin/env bash
# Run offline under Plasma with the x86 and x64 builds of WineMonoTest.cs.
set -euo pipefail
[[ $EUID != 0 ]]
test -s /usr/share/wine/mono/wine-mono-11.3.0/support/winemono-support.msi
test -f "${1:?path to x86 test executable}"
test -f "${2:?path to x64 test executable}"
export WINEDEBUG=-all
export WINEPREFIX
WINEPREFIX=$(mktemp -d)
trap 'wineserver -k || true; rm -rf -- "$WINEPREFIX"' EXIT
timeout 120 wine "$1" | tr -d '\r' | grep -Fx 'Wine Mono OK (32-bit)'
timeout 60 wine "$2" | tr -d '\r' | grep -Fx 'Wine Mono OK (64-bit)'
