#!/usr/bin/bash
# Run as the logged-in Plasma user after declining MOK enrollment.
set -euo pipefail
mokutil --sb-state | grep 'SecureBoot enabled'
test -r /run/sysvoid-nouveau.env
test ! -e /sys/module/nvidia
test -e /usr/share/vulkan/icd.d/nvidia_icd.x86_64.json
systemctl --user is-active plasma-kwin_wayland.service plasma-plasmashell.service
while IFS= read -r entry; do
    case "$entry" in
        DISPLAY=*|WAYLAND_DISPLAY=*|XAUTHORITY=*|VK_LOADER_DRIVERS_DISABLE=*) export "$entry" ;;
    esac
done < <(systemctl --user show-environment)
export QT_QPA_PLATFORM=wayland
timeout 5 xdpyinfo | grep 'dimensions:'
timeout 5 qdbus-qt6 org.kde.plasmashell /PlasmaShell org.kde.PlasmaShell.evaluateScript \
    'print(desktops().length + " " + panels().length + " " + desktops()[0].wallpaperPlugin)' |
    grep -E '^[1-9][0-9]* [1-9][0-9]* org.sysvoid.live$'
for pid in $(pgrep -u "$UID" -x Xwayland); do
    tr '\0' '\n' <"/proc/$pid/environ" | grep '^VK_LOADER_DRIVERS_DISABLE=nvidia_icd.x86_64.json,nvidia_icd.i686.json$'
done
timeout 12 vulkaninfo --summary 2>&1 | grep -i 'nvidia_icd.x86_64.json.*ignored' | head -c 240
echo 'PASS: responsive Xwayland, shell, desktop, panel and Vulkan fallback'
