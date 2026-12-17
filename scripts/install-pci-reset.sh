#!/usr/bin/bash
# Backport the image's board-specific service to an existing sysVoid install.
# No shutdown or restart. The service checks hardware on the next boot.
set -euo pipefail
test "$EUID" = 0 || { echo 'Run as root on an installed sysVoid system.' >&2; exit 1; }
grep -Fxq 'NAME="sysVoid OS"' /etc/os-release
if grep -qw rd.live.image /proc/cmdline; then
    echo 'Install to disk first.' >&2
    exit 1
fi
src=$(cd "$(dirname "$0")/../kiwi/root/usr/lib/systemd" && pwd)
unit=sysvoid-pci-reset.service
preset=69-sysvoid-reset.preset
install -Dm644 "$src/system/$unit" "/usr/lib/systemd/system/$unit"
install -Dm644 "$src/system-preset/$preset" "/usr/lib/systemd/system-preset/$preset"
restorecon "/usr/lib/systemd/system/$unit" "/usr/lib/systemd/system-preset/$preset"
systemctl daemon-reload
systemctl enable "$unit"
if test -f /usr/lib/systemd/system/sysvoid-efi-reset.service; then
    install -d /etc/systemd/system-preset
    echo 'disable sysvoid-efi-reset.service' > /etc/systemd/system-preset/68-sysvoid-legacy.preset
    systemctl disable sysvoid-efi-reset.service
fi
systemctl is-enabled "$unit"
