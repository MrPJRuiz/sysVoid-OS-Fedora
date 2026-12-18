#!/usr/bin/bash
# Unprivileged fixtures. Never write to real sysfs or load host modules.
set -euo pipefail
src=$(realpath "$(dirname "$0")/../scripts/nvidia")
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
cd "$tmp"
mkdir -p sys/bus/pci/devices/card sys/module run etc/rpm bundle state
touch cmdline
for f in recover session choice; do
    sed -e "s|/sys/|$tmp/sys/|g;s|/run/sysvoid|$tmp/run/sysvoid|g" \
        -e "s|/etc/rpm/|$tmp/etc/rpm/|g;s|/proc/cmdline|$tmp/cmdline|g" \
        -e "s|/usr/share/sysvoid/nvidia|$tmp/bundle|g;s|/var/lib/sysvoid-graphics|$tmp/state|g" \
        "$src/$f.sh" >"$f"
done
# Run only the bundle and hardware checks. Exclude privileged installation.
sed -e '/^if grep -qw rd.live.image/,$d' -e "s|/sys/|$tmp/sys/|g;s|/usr/share/sysvoid/nvidia|$tmp/bundle|g" \
    "$src/../install-nvidia.sh" >installer
echo 0x2204 >bundle/gpu-ids
echo test >bundle/kernel
(cd bundle && sha256sum kernel >SHA256SUMS)
dev=sys/bus/pci/devices/card
flag=run/sysvoid-nouveau.env
modprobe() { echo "$1" >>loads; ln -s "$PWD/$1" sys/bus/pci/devices/card/driver; }
export -f modprobe
reject() {
    if bash choice probe >/dev/null 2>&1 || bash installer >/dev/null 2>&1; then
        echo "Unexpected install offer" >&2
        exit 1
    fi
}
idle() {
    bash recover
    test ! -e loads
    test ! -e "$flag"
}
echo 0x030000 >"$dev/class"
echo 0x2204 >"$dev/device"
for vendor in 0x1af4 0x8086 0x1002;do
    echo "$vendor" >"$dev/vendor"
    reject
    idle
done
echo 0x10de >"$dev/vendor"
idle
test "$(bash choice probe)" = available
bash installer --check
touch etc/rpm/macros.sysvoid-nvidia
echo nomodeset >cmdline
idle
echo rd.live.image >cmdline
if bash choice probe; then exit 1; fi
: >cmdline
echo 0x040300 >"$dev/class"
reject
idle
echo 0x030200 >"$dev/class"
echo vfio-pci >"$dev/driver_override"
reject
idle
echo '(null)' >"$dev/driver_override"
ln -s "$PWD/vfio-pci" "$dev/driver"
reject
idle
ln -sfn "$PWD/nvidia" "$dev/driver"
mkdir sys/module/nvidia
idle
other=sys/bus/pci/devices/another
cp -a "$dev" "$other"
ln -sfn "$PWD/nouveau" "$other/driver"
touch "$flag"
idle
echo 0x1340 >"$other/device"
reject
rm "$other/driver" "$other/vendor"
rmdir sys/module/nvidia
rm "$dev/driver"
bash recover
bash recover
test "$(cat loads)" = nouveau
unset VK_LOADER_DRIVERS_DISABLE
source session
test "$VK_LOADER_DRIVERS_DISABLE" = nvidia_icd.x86_64.json,nvidia_icd.i686.json
export VK_LOADER_DRIVERS_DISABLE=custom.json
source session
source session
test "$VK_LOADER_DRIVERS_DISABLE" = custom.json,nvidia_icd.x86_64.json,nvidia_icd.i686.json
echo 'PASS: Intel, AMD, VM, audio, unsupported, passthrough, mixed drivers, opt-in and Nouveau recovery'
