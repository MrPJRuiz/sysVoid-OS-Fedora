#!/usr/bin/bash
# Unprivileged fixture tests. Never write to real sysfs or load host modules.
set -euo pipefail
src=$(realpath "$(dirname "$0")/../scripts/nvidia")
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
cd "$tmp"
mkdir -p sys/bus/pci/devices/card sys/module run
sed -e 's|/sys/|./sys/|g' -e 's|/run/sysvoid|./run/sysvoid|g' "$src/recover.sh" >recover
sed 's|/run/sysvoid|./run/sysvoid|g' "$src/session.sh" >session
dev=sys/bus/pci/devices/card
echo 0x030000 >"$dev/class"
echo 0x1af4 >"$dev/vendor"
modprobe() { echo "$1" >>loads; ln -s "$PWD/$1" "$dev/driver"; }
export -f modprobe
bash recover
test ! -e loads && test ! -e run/sysvoid-nouveau.env
echo 0x10de >"$dev/vendor"
ln -s "$PWD/nvidia" "$dev/driver"
mkdir sys/module/nvidia
bash recover
test ! -e loads && test ! -e run/sysvoid-nouveau.env
rmdir sys/module/nvidia
rm "$dev/driver"
bash recover
bash recover
test "$(cat loads)" = nouveau
source session
test "$VK_LOADER_DRIVERS_DISABLE" = nvidia_icd.x86_64.json,nvidia_icd.i686.json
echo 'PASS: virtual GPU, NVIDIA, unbound GPU, Nouveau and session environment'
