#!/usr/bin/bash
# Run before the greeter, even if RPM Fusion's exact blacklist condition changed.
set -eu
envfile=/run/sysvoid-nouveau.env
rm -f -- "$envfile"
# Only recover a driver installation requested through sysVoid. A module
# load can affect every unbound card, and the Vulkan filter is session-wide.
[[ -f /etc/rpm/macros.sysvoid-nvidia ]] || exit 0
grep -qw nomodeset /proc/cmdline && exit 0
scan_displays() {
    local dev
    unbound=false
    nouveau=false
    for dev in /sys/bus/pci/devices/*; do
        [[ -r $dev/vendor && $(<"$dev/vendor") == 0x10de && $(<"$dev/class") == 0x03* ]] || continue
        case $(readlink "$dev/driver" || :) in
            */nvidia) exit 0 ;;
            */nouveau) nouveau=true ;;
            '')
                if [[ ! -s $dev/driver_override || $(<"$dev/driver_override") == "(null)" ]]; then
                    unbound=true
                fi ;;
        esac
    done
}
scan_displays
if $unbound && [[ ! -d /sys/module/nvidia ]]; then
    modprobe nouveau || echo "Nouveau unavailable" >&2
    scan_displays
fi
if $nouveau; then
    echo 'VK_LOADER_DRIVERS_DISABLE=nvidia_icd.x86_64.json,nvidia_icd.i686.json' > "$envfile"
    echo "Using Nouveau. Skipping the inactive NVIDIA Vulkan driver during login."
fi
