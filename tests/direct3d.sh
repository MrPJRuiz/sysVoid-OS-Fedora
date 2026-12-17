#!/usr/bin/bash
# Run in a disposable desktop user's session on Build 8.
set -euo pipefail
[[ $EUID != 0 && $(command -v wine) == /usr/local/bin/wine ]]
python3 -c 'import sys,ssl,pyexpat,sqlite3; print(sys.version,pyexpat.EXPAT_VERSION); assert sys.version_info[:3]==(3,15,3)'
python --version
wine --version
root=/usr/share/sysvoid/d3d
work=$(mktemp -d -p "$HOME")
cd "$work"
export WINEPREFIX="$work/prefix" SYSVOID_WINE_DEBUG=1 WINEDEBUG=-all
echo "Results in $work"
cp "$root/x64/probe.exe" test64.exe
cp "$root/x32/probe.exe" test32.exe
test_device() {
    local log="$1-$2-$3.log"
    echo "$1, D3D$2, $3-bit"
    SYSVOID_WINE_RENDERER=$1 timeout 180 wine "./test$3.exe" "$2" > "$log" 2>&1 || {
        tail -12 "$log"; return 1
    }
    grep '^sysVoid:' "$log"
    grep 'HRESULT 0$' <(tr -d '\r' < "$log")
}
test_device auto 11 64
for bits in 64 32; do
    test_device probe 11 "$bits"
    grep -m1 'DXVK: 3\.2\.1' "probe-11-$bits.log"
    test_device probe 12 "$bits"
    grep -m1 'vkd3d-proton - applicationVersion: 3\.2\.' "probe-12-$bits.log"
done
export VK_DRIVER_FILES=/nonexistent-sysvoid-test.json
for bits in 64 32; do
    test_device auto 11 "$bits"
    grep -q '^sysVoid: WineD3D' "auto-11-$bits.log"
    if grep -q 'DXVK: ' "auto-11-$bits.log"; then exit 1; fi
done
echo "PASS: Direct3D devices and automatic fallback"
