#!/usr/bin/bash
# Run before the greeter, even if RPM Fusion's exact blacklist condition changed.
set -eu
for dev in /sys/bus/pci/devices/*; do
    [[ -r $dev/vendor && $(<"$dev/vendor") == 0x10de && $(<"$dev/class") == 0x03* ]] || continue
    if [[ ! -L $dev/driver && ! -d /sys/module/nvidia ]]; then
        modprobe nouveau || echo "Nouveau unavailable for $dev" >&2
    fi
    if [[ $(readlink -f "$dev/driver") == */nouveau ]]; then
        echo 'VK_LOADER_DRIVERS_DISABLE=nvidia_icd.x86_64.json,nvidia_icd.i686.json' > /run/sysvoid-nouveau.env
        echo "Using Nouveau. Skipping the inactive NVIDIA Vulkan driver during login."
    fi
done
