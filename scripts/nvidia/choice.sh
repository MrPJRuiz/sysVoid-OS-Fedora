#!/usr/bin/bash
set -eu
grep -qw rd.live.image /proc/cmdline && exit 1
supported=false
for dev in /sys/bus/pci/devices/*; do
    [[ -r $dev/vendor && $(<"$dev/vendor") == 0x10de && $(<"$dev/class") == 0x03* ]] || continue
    if [[ -s $dev/driver_override && $(<"$dev/driver_override") != "(null)" ]]; then
        echo "Leaving the NVIDIA device with its configured driver override." >&2
        exit 1
    fi
    case $(readlink "$dev/driver" || :) in ''|*/nvidia|*/nouveau) ;; *) exit 1 ;; esac
    grep -Fxq "$(<"$dev/device")" /usr/share/sysvoid/nvidia/gpu-ids || exit 1
    supported=true
done
$supported || exit 1
cd /var/lib/sysvoid-graphics
case ${1:-} in
    probe) if [[ -e requested ]]; then echo requested; else echo available; fi ;;
    install) touch requested ;;
    skip) rm -f requested ;;
    *) exit 2 ;;
esac
